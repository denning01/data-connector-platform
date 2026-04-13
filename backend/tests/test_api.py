"""
tests/test_api.py
──────────────────
Integration-style tests for the DRF API endpoints.
Uses Django's test client + SimpleTestCase / TestCase.
External DB calls are mocked.
"""

from __future__ import annotations

import json
from unittest.mock import patch, MagicMock

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from api.models import DatabaseConnection, UserProfile, ExportFile
from api.utils.encryption import encrypt


def create_user(username: str, role: str = "user", password: str = "testpass123") -> User:
    user = User.objects.create_user(username=username, password=password)
    UserProfile.objects.create(user=user, role=role)
    return user


def auth_client(user: User) -> APIClient:
    client = APIClient()
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return client


def make_connection(owner: User, name: str = "test-conn") -> DatabaseConnection:
    return DatabaseConnection.objects.create(
        owner=owner,
        name=name,
        db_type="postgresql",
        host="localhost",
        port=5432,
        database="mydb",
        username="user",
        encrypted_password=encrypt("secret"),
    )


# ── Auth ─────────────────────────────────────────────────────────────────────────

class TestRegister(TestCase):
    def test_register_creates_user(self):
        client = APIClient()
        resp = client.post("/api/auth/register/", {
            "username": "alice",
            "password": "strongpass1",
            "email": "alice@example.com",
            "role": "user",
        }, format="json")
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data["success"])
        self.assertIn("tokens", data)

    def test_register_duplicate_fails(self):
        create_user("bob")
        client = APIClient()
        resp = client.post("/api/auth/register/", {
            "username": "bob",
            "password": "strongpass1",
        }, format="json")
        self.assertEqual(resp.status_code, 400)


class TestLogin(TestCase):
    def setUp(self):
        self.user = create_user("carol")

    def test_valid_login_returns_tokens(self):
        client = APIClient()
        resp = client.post("/api/auth/login/", {
            "username": "carol",
            "password": "testpass123",
        }, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("tokens", resp.json())

    def test_invalid_password_returns_401(self):
        client = APIClient()
        resp = client.post("/api/auth/login/", {
            "username": "carol",
            "password": "wrongpass",
        }, format="json")
        self.assertEqual(resp.status_code, 401)


# ── Connections ──────────────────────────────────────────────────────────────────

class TestConnectionCRUD(TestCase):
    def setUp(self):
        self.user = create_user("dave")
        self.client = auth_client(self.user)

    def test_create_connection(self):
        resp = self.client.post("/api/connections/", {
            "name": "my-pg",
            "db_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "database": "db",
            "username": "user",
            "password": "pass",
        }, format="json")
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.json()["success"])

    def test_list_connections(self):
        make_connection(self.user)
        resp = self.client.get("/api/connections/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()["data"]), 1)

    def test_cannot_see_others_connections(self):
        other = create_user("eve")
        make_connection(other, name="others-conn")
        resp = self.client.get("/api/connections/")
        self.assertEqual(len(resp.json()["data"]), 0)

    def test_delete_connection(self):
        conn = make_connection(self.user)
        resp = self.client.delete(f"/api/connections/{conn.pk}/")
        self.assertEqual(resp.status_code, 204)

    def test_other_user_cannot_delete(self):
        other = create_user("frank")
        conn = make_connection(other)
        resp = self.client.delete(f"/api/connections/{conn.pk}/")
        self.assertIn(resp.status_code, [403, 404])


# ── Extraction ───────────────────────────────────────────────────────────────────

class TestExtract(TestCase):
    def setUp(self):
        self.user = create_user("grace")
        self.client = auth_client(self.user)
        self.conn = make_connection(self.user)

    @patch("api.services.extraction_service.ConnectorFactory")
    def test_extract_success(self, mock_factory):
        mock_connector = MagicMock()
        mock_connector.fetch_batch.return_value = [{"id": 1}, {"id": 2}]
        mock_connector.__enter__ = lambda s: s
        mock_connector.__exit__ = MagicMock(return_value=False)
        mock_factory.create.return_value = mock_connector

        resp = self.client.post("/api/extract/", {
            "connection_id": self.conn.pk,
            "batch_size": 50,
        }, format="json")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["rows_extracted"], 2)

    def test_extract_missing_connection(self):
        resp = self.client.post("/api/extract/", {
            "connection_id": 99999,
            "batch_size": 10,
        }, format="json")
        self.assertEqual(resp.status_code, 404)

    def test_extract_requires_auth(self):
        resp = APIClient().post("/api/extract/", {"connection_id": 1, "batch_size": 10}, format="json")
        self.assertEqual(resp.status_code, 401)


# ── Submit ───────────────────────────────────────────────────────────────────────

class TestSubmitData(TestCase):
    def setUp(self):
        self.user = create_user("henry")
        self.client = auth_client(self.user)

    def test_submit_data_stores_records(self):
        resp = self.client.post("/api/submit-data/", {
            "rows": [{"col_a": "val1"}, {"col_a": "val2"}],
        }, format="json")
        self.assertEqual(resp.status_code, 201)
        data = resp.json()["data"]
        self.assertEqual(data["records_saved"], 2)

    def test_submit_empty_rows_fails(self):
        resp = self.client.post("/api/submit-data/", {"rows": []}, format="json")
        self.assertEqual(resp.status_code, 400)


# ── Files ────────────────────────────────────────────────────────────────────────

class TestFileAccess(TestCase):
    def setUp(self):
        self.owner = create_user("iris")
        self.other = create_user("jack")
        self.admin = create_user("admin_user", role="admin")

    def _make_file(self, owner: User) -> ExportFile:
        return ExportFile.objects.create(
            owner=owner,
            file_format="json",
            source_connection_name="test",
            source_db_type="postgresql",
            row_count=5,
        )

    def test_owner_can_list_file(self):
        self._make_file(self.owner)
        resp = auth_client(self.owner).get("/api/files/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()["data"]), 1)

    def test_other_user_cannot_see_file(self):
        self._make_file(self.owner)
        resp = auth_client(self.other).get("/api/files/")
        self.assertEqual(len(resp.json()["data"]), 0)

    def test_admin_sees_all_files(self):
        self._make_file(self.owner)
        self._make_file(self.other)
        resp = auth_client(self.admin).get("/api/files/")
        self.assertEqual(len(resp.json()["data"]), 2)

    def test_share_file_grants_access(self):
        f = self._make_file(self.owner)
        auth_client(self.owner).post(
            f"/api/files/{f.pk}/share/",
            {"usernames": [self.other.username]},
            format="json",
        )
        resp = auth_client(self.other).get("/api/files/")
        self.assertEqual(len(resp.json()["data"]), 1)
