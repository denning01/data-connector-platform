"""
tests/test_connectors.py
─────────────────────────
Unit tests for the connector abstraction layer.
All external DB calls are mocked so no live connection is required.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from connectors.factory import ConnectorFactory
from connectors.base_connector import BaseConnector
from connectors.postgres_connector import PostgresConnector
from connectors.mysql_connector import MySQLConnector
from connectors.mongo_connector import MongoConnector
from connectors.clickhouse_connector import ClickHouseConnector


SAMPLE_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "testdb",
    "username": "user",
    "password": "pass",
    "query": "SELECT 1",
}


# ── Factory ─────────────────────────────────────────────────────────────────────

class TestConnectorFactory:
    def test_creates_postgres_connector(self):
        conn = ConnectorFactory.create("postgresql", SAMPLE_CONFIG)
        assert isinstance(conn, PostgresConnector)

    def test_creates_mysql_connector(self):
        conn = ConnectorFactory.create("mysql", SAMPLE_CONFIG)
        assert isinstance(conn, MySQLConnector)

    def test_creates_mongo_connector(self):
        conn = ConnectorFactory.create("mongodb", SAMPLE_CONFIG)
        assert isinstance(conn, MongoConnector)

    def test_creates_clickhouse_connector(self):
        conn = ConnectorFactory.create("clickhouse", SAMPLE_CONFIG)
        assert isinstance(conn, ClickHouseConnector)

    def test_case_insensitive(self):
        conn = ConnectorFactory.create("PostgreSQL", SAMPLE_CONFIG)
        assert isinstance(conn, PostgresConnector)

    def test_alias_mariadb(self):
        conn = ConnectorFactory.create("mariadb", SAMPLE_CONFIG)
        assert isinstance(conn, MySQLConnector)

    def test_unknown_type_raises_value_error(self):
        with pytest.raises(ValueError, match="Unknown database type"):
            ConnectorFactory.create("oracle", SAMPLE_CONFIG)

    def test_supported_types(self):
        types = ConnectorFactory.supported_types()
        assert "postgresql" in types
        assert "mongodb" in types

    def test_connector_is_base_connector(self):
        conn = ConnectorFactory.create("postgresql", SAMPLE_CONFIG)
        assert isinstance(conn, BaseConnector)


# ── PostgreSQL ──────────────────────────────────────────────────────────────────

class TestPostgresConnector:
    @patch("connectors.postgres_connector.psycopg2.connect")
    def test_connect_success(self, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        connector = PostgresConnector(SAMPLE_CONFIG)
        connector.connect()

        mock_connect.assert_called_once()
        assert connector.is_connected

    @patch("connectors.postgres_connector.psycopg2.connect")
    def test_connect_failure_raises_connection_error(self, mock_connect):
        import psycopg2
        mock_connect.side_effect = psycopg2.OperationalError("refused")

        connector = PostgresConnector(SAMPLE_CONFIG)
        with pytest.raises(ConnectionError):
            connector.connect()

    @patch("connectors.postgres_connector.psycopg2.connect")
    def test_fetch_batch_returns_dicts(self, mock_connect):
        mock_cursor = MagicMock()
        mock_cursor.__enter__ = lambda s: s
        mock_cursor.__exit__ = MagicMock(return_value=False)
        mock_cursor.fetchmany.return_value = [{"id": 1, "name": "Alice"}]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        connector = PostgresConnector(SAMPLE_CONFIG)
        connector.connect()
        rows = connector.fetch_batch(10)

        assert isinstance(rows, list)
        assert rows[0]["name"] == "Alice"

    def test_fetch_batch_without_connect_raises(self):
        connector = PostgresConnector(SAMPLE_CONFIG)
        with pytest.raises(RuntimeError, match="connect()"):
            connector.fetch_batch()

    @patch("connectors.postgres_connector.psycopg2.connect")
    def test_close(self, mock_connect):
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn

        connector = PostgresConnector(SAMPLE_CONFIG)
        connector.connect()
        connector.close()

        mock_conn.close.assert_called_once()
        assert not connector.is_connected

    @patch("connectors.postgres_connector.psycopg2.connect")
    def test_context_manager(self, mock_connect):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.__enter__ = lambda s: s
        mock_cursor.__exit__ = MagicMock(return_value=False)
        mock_cursor.fetchmany.return_value = []
        mock_conn.cursor.return_value = mock_cursor
        mock_connect.return_value = mock_conn

        with PostgresConnector(SAMPLE_CONFIG) as conn:
            conn.fetch_batch(5)

        mock_conn.close.assert_called_once()


# ── MongoDB ─────────────────────────────────────────────────────────────────────

class TestMongoConnector:
    MONGO_CONFIG = {
        **SAMPLE_CONFIG,
        "port": 27017,
        "collection": "users",
    }

    @patch("connectors.mongo_connector.MongoClient")
    def test_connect_success(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        connector = MongoConnector(self.MONGO_CONFIG)
        connector.connect()

        assert connector.is_connected

    @patch("connectors.mongo_connector.MongoClient")
    def test_fetch_batch(self, mock_client_cls):
        from bson import ObjectId

        mock_doc = {"_id": ObjectId(), "name": "Bob", "age": 30}
        mock_collection = MagicMock()
        mock_collection.find.return_value.__iter__ = lambda s: iter([mock_doc])
        mock_collection.find.return_value.limit.return_value = [mock_doc]

        mock_db = MagicMock()
        mock_db.__getitem__ = MagicMock(return_value=mock_collection)

        mock_client = MagicMock()
        mock_client.__getitem__ = MagicMock(return_value=mock_db)
        mock_client_cls.return_value = mock_client

        connector = MongoConnector(self.MONGO_CONFIG)
        connector.connect()
        rows = connector.fetch_batch(10)

        assert isinstance(rows, list)
        # ObjectId should be stringified
        for row in rows:
            if "_id" in row:
                assert isinstance(row["_id"], str)
