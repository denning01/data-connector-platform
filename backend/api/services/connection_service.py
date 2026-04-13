"""
api/services/connection_service.py
────────────────────────────────────
Business logic for DatabaseConnection CRUD.
Views delegate here; no DB queries live in views.py.
"""

from __future__ import annotations

import logging
from typing import Any

from django.contrib.auth.models import User

from api.models import DatabaseConnection
from api.utils.encryption import decrypt
from connectors.factory import ConnectorFactory

logger = logging.getLogger("api")


def build_connector_config(connection: DatabaseConnection) -> dict[str, Any]:
    """
    Assemble the plain-dict config that connectors expect from a
    DatabaseConnection model instance.  Decrypts the password here.
    """
    config: dict[str, Any] = {
        "host": connection.host,
        "port": connection.port,
        "database": connection.database,
        "username": connection.username,
        "password": decrypt(connection.encrypted_password),
    }
    # Merge extra_config (e.g. SSL mode, Mongo collection, ClickHouse query)
    config.update(connection.extra_config or {})
    return config


def test_connection(connection: DatabaseConnection) -> dict[str, Any]:
    """
    Attempt to open and immediately close a connector to validate credentials.
    Returns {"success": True} or {"success": False, "error": "..."}.
    """
    config = build_connector_config(connection)
    try:
        connector = ConnectorFactory.create(connection.db_type, config)
        connector.connect()
        connector.close()
        return {"success": True}
    except Exception as exc:  # noqa: BLE001
        logger.warning("test_connection failed for %s: %s", connection.name, exc)
        return {"success": False, "error": str(exc)}


def get_user_connections(user: User):
    """Return all DatabaseConnections owned by *user*."""
    return DatabaseConnection.objects.filter(owner=user).order_by("-created_at")
