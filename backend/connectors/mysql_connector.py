"""
connectors/mysql_connector.py
──────────────────────────────
Concrete connector for MySQL / MariaDB using mysqlclient (MySQLdb).
"""

from __future__ import annotations

import logging
from typing import Any

import MySQLdb
import MySQLdb.cursors

from .base_connector import BaseConnector

logger = logging.getLogger("connectors")


class MySQLConnector(BaseConnector):
    """
    Connects to a MySQL / MariaDB database and fetches rows in batches.

    Config keys: host, port, database, username, password, query
    Optional:     charset (default: utf8mb4)
    """

    def connect(self) -> None:
        cfg = self.config
        try:
            self._connection = MySQLdb.connect(
                host=cfg["host"],
                port=int(cfg.get("port", 3306)),
                db=cfg["database"],
                user=cfg["username"],
                passwd=cfg["password"],
                charset=cfg.get("charset", "utf8mb4"),
                connect_timeout=10,
                cursorclass=MySQLdb.cursors.DictCursor,
            )
            logger.info("MySQLConnector: connected to %s/%s", cfg["host"], cfg["database"])
        except MySQLdb.OperationalError as exc:
            logger.error("MySQLConnector: connection failed – %s", exc)
            raise ConnectionError(str(exc)) from exc

    def fetch_batch(self, batch_size: int = 100) -> list[dict[str, Any]]:
        if not self.is_connected:
            raise RuntimeError("Call connect() before fetch_batch()")

        query = self.config.get("query", "SELECT 1")
        with self._connection.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchmany(batch_size)

        result = [dict(row) for row in rows]
        logger.debug("MySQLConnector: fetched %d rows", len(result))
        return result

    def close(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("MySQLConnector: connection closed")
