"""
connectors/clickhouse_connector.py
────────────────────────────────────
Concrete connector for ClickHouse using clickhouse-connect.
"""

from __future__ import annotations

import logging
from typing import Any

import clickhouse_connect
from clickhouse_connect.driver.exceptions import ClickHouseError

from .base_connector import BaseConnector

logger = logging.getLogger("connectors")


class ClickHouseConnector(BaseConnector):
    """
    Connects to a ClickHouse database and retrieves rows in batches.

    Config keys: host, port, database, username, password, query
    Optional:     secure (default: False), verify (default: True)
    """

    def connect(self) -> None:
        cfg = self.config
        try:
            self._connection = clickhouse_connect.get_client(
                host=cfg["host"],
                port=int(cfg.get("port", 8123)),
                database=cfg["database"],
                username=cfg.get("username", "default"),
                password=cfg.get("password", ""),
                secure=cfg.get("secure", False),
                verify=cfg.get("verify", True),
                connect_timeout=10,
            )
            # Ping to validate
            self._connection.ping()
            logger.info(
                "ClickHouseConnector: connected to %s/%s", cfg["host"], cfg["database"]
            )
        except ClickHouseError as exc:
            logger.error("ClickHouseConnector: connection failed – %s", exc)
            raise ConnectionError(str(exc)) from exc

    def fetch_batch(self, batch_size: int = 100) -> list[dict[str, Any]]:
        if not self.is_connected:
            raise RuntimeError("Call connect() before fetch_batch()")

        query = self.config.get("query", "SELECT 1")
        # Append LIMIT only when query doesn't already have one
        if "limit" not in query.lower():
            query = f"{query.rstrip(';')} LIMIT {batch_size}"

        result_set = self._connection.query(query)
        column_names = result_set.column_names
        rows = [dict(zip(column_names, row)) for row in result_set.result_rows]
        logger.debug("ClickHouseConnector: fetched %d rows", len(rows))
        return rows

    def close(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("ClickHouseConnector: connection closed")
