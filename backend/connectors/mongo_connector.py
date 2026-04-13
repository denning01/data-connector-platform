"""
connectors/mongo_connector.py
──────────────────────────────
Concrete connector for MongoDB using pymongo.
Fetches documents from a collection and serialises ObjectId / datetime
values to JSON-safe strings.
"""

from __future__ import annotations

import logging
from typing import Any
from bson import ObjectId
from datetime import datetime

from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure

from .base_connector import BaseConnector

logger = logging.getLogger("connectors")


def _sanitise(value: Any) -> Any:
    """Recursively convert BSON types to JSON-serialisable equivalents."""
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _sanitise(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitise(item) for item in value]
    return value


class MongoConnector(BaseConnector):
    """
    Connects to a MongoDB instance and returns documents from a collection
    as plain dicts.

    Config keys: host, port, database, username, password, collection
    Optional:     auth_source (default: admin), tls (default: False)
    """

    def connect(self) -> None:
        cfg = self.config
        try:
            auth_source = cfg.get("auth_source", "admin")
            tls = cfg.get("tls", False)

            uri_parts = [f"mongodb://"]
            if cfg.get("username"):
                uri_parts.append(f"{cfg['username']}:{cfg['password']}@")
            uri_parts.append(f"{cfg['host']}:{int(cfg.get('port', 27017))}/")
            uri_parts.append(f"?authSource={auth_source}")
            if tls:
                uri_parts.append("&tls=true")

            uri = "".join(uri_parts)
            self._connection = MongoClient(uri, serverSelectionTimeoutMS=10_000)
            # Force a connection to validate credentials
            self._connection.server_info()
            logger.info("MongoConnector: connected to %s/%s", cfg["host"], cfg["database"])
        except (ConnectionFailure, OperationFailure) as exc:
            logger.error("MongoConnector: connection failed – %s", exc)
            raise ConnectionError(str(exc)) from exc

    def fetch_batch(self, batch_size: int = 100) -> list[dict[str, Any]]:
        if not self.is_connected:
            raise RuntimeError("Call connect() before fetch_batch()")

        cfg = self.config
        db = self._connection[cfg["database"]]
        collection = db[cfg.get("collection", "")]

        filter_query = cfg.get("filter", {})
        projection = cfg.get("projection") or None

        cursor = collection.find(filter_query, projection).limit(batch_size)
        result = [_sanitise(doc) for doc in cursor]
        logger.debug("MongoConnector: fetched %d documents", len(result))
        return result

    def close(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("MongoConnector: connection closed")
