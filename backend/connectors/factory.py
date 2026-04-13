"""
connectors/factory.py
──────────────────────
Factory that maps a database type string to the concrete connector class.

Design decision: a plain dict registry instead of class-level decorators
keeps the factory simple, easy to test, and trivially extensible – adding
a new database type requires only:
  1. Create a new concrete connector in its own module.
  2. Add one line to CONNECTOR_REGISTRY.
"""

from __future__ import annotations

import logging
from typing import Any, Type

from .base_connector import BaseConnector
from .postgres_connector import PostgresConnector
from .mysql_connector import MySQLConnector
from .mongo_connector import MongoConnector
from .clickhouse_connector import ClickHouseConnector

logger = logging.getLogger("connectors")

# ── Registry ────────────────────────────────────────────────────────────────────
CONNECTOR_REGISTRY: dict[str, Type[BaseConnector]] = {
    "postgresql": PostgresConnector,
    "postgres": PostgresConnector,
    "mysql": MySQLConnector,
    "mariadb": MySQLConnector,
    "mongodb": MongoConnector,
    "mongo": MongoConnector,
    "clickhouse": ClickHouseConnector,
}


class ConnectorFactory:
    """
    Factory for creating BaseConnector instances.

    Usage
    -----
    connector = ConnectorFactory.create("postgresql", decrypted_config)
    with connector:
        rows = connector.fetch_batch(500)
    """

    @staticmethod
    def create(db_type: str, config: dict[str, Any]) -> BaseConnector:
        """
        Instantiate the appropriate connector.

        Parameters
        ----------
        db_type:
            One of the keys in CONNECTOR_REGISTRY (case-insensitive).
        config:
            Decrypted connection configuration dict.

        Raises
        ------
        ValueError
            When *db_type* is not registered.
        """
        key = db_type.lower().strip()
        connector_cls = CONNECTOR_REGISTRY.get(key)
        if connector_cls is None:
            supported = ", ".join(sorted(CONNECTOR_REGISTRY.keys()))
            raise ValueError(
                f"Unknown database type '{db_type}'. "
                f"Supported types: {supported}"
            )

        logger.debug("ConnectorFactory: creating %s for type '%s'", connector_cls.__name__, key)
        return connector_cls(config)

    @staticmethod
    def supported_types() -> list[str]:
        """Return the list of canonical (display) type names."""
        return ["postgresql", "mysql", "mongodb", "clickhouse"]
