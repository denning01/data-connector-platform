"""
connectors/postgres_connector.py
─────────────────────────────────
Concrete connector for PostgreSQL using psycopg2.
Supports server-side cursors for memory-efficient batch fetching.
"""

from __future__ import annotations

import logging
from typing import Any

import psycopg2
import psycopg2.extras

from .base_connector import BaseConnector

logger = logging.getLogger("connectors")


class PostgresConnector(BaseConnector):
    """
    Connects to a PostgreSQL database and streams rows in batches.

    Config keys: host, port, database, username, password, query
    Optional:     ssl_mode (default: prefer)
    """

    def connect(self) -> None:
        cfg = self.config
        try:
            self._connection = psycopg2.connect(
                host=cfg["host"],
                port=int(cfg.get("port", 5432)),
                dbname=cfg["database"],
                user=cfg["username"],
                password=cfg["password"],
                sslmode=cfg.get("ssl_mode", "prefer"),
                connect_timeout=10,
            )

            # ✅ Disable autocommit so transactions can be used
            self._connection.set_session(readonly=True)
            self._connection.autocommit = False

            logger.info(
                "PostgresConnector: connected to %s/%s",
                cfg["host"],
                cfg["database"],
            )

        except psycopg2.OperationalError as exc:
            logger.error("PostgresConnector: connection failed – %s", exc)
            raise ConnectionError(str(exc)) from exc

    def fetch_batch(self, batch_size: int = 100) -> list[dict[str, Any]]:
        if not self.is_connected:
            raise RuntimeError("Call connect() before fetch_batch()")

        query = self.config.get("query", "SELECT 1")
        cursor_name = "dcp_server_cursor"

        # ✅ Ensure a transaction is active for the named cursor
        with self._connection:
            with self._connection.cursor(
                name=cursor_name,
                cursor_factory=psycopg2.extras.RealDictCursor,
            ) as cursor:
                cursor.execute(query)
                rows = cursor.fetchmany(batch_size)

        result = [dict(row) for row in rows]
        logger.debug("PostgresConnector: fetched %d rows", len(result))
        return result

    def close(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("PostgresConnector: connection closed")