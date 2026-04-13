"""
connectors/base_connector.py
─────────────────────────────
Abstract base class that defines the contract every database connector
must fulfil.  The Factory pattern (factory.py) uses this type for
type-checking and to instantiate the correct concrete implementation.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

logger = logging.getLogger("connectors")


class BaseConnector(ABC):
    """
    Contract for all database connectors.

    Every subclass MUST implement:
        connect()            – establish a live connection
        fetch_batch()        – pull *batch_size* rows and return them as a
                               list of plain dicts (column → value)
        close()              – release the connection / cursor

    The class also provides a context-manager interface so callers can use:

        with factory.get_connector(config) as conn:
            rows = conn.fetch_batch(500)
    """

    def __init__(self, config: dict[str, Any]) -> None:
        """
        Parameters
        ----------
        config:
            Decrypted connection config dict.  Expected keys vary per
            connector but at minimum include *host*, *port*, *database*,
            *username*, and *password*.
        """
        self.config = config
        self._connection: Any = None
        logger.debug(
            "%s initialised for host=%s db=%s",
            self.__class__.__name__,
            config.get("host", "n/a"),
            config.get("database", "n/a"),
        )

    # ── Abstract interface ──────────────────────────────────────────────────

    @abstractmethod
    def connect(self) -> None:
        """Open a connection to the remote database."""

    @abstractmethod
    def fetch_batch(self, batch_size: int = 100) -> list[dict[str, Any]]:
        """
        Retrieve up to *batch_size* rows from the configured source.

        Returns
        -------
        list[dict]
            Each element is a row represented as ``{column_name: value}``.
        """

    @abstractmethod
    def close(self) -> None:
        """Release all resources held by this connector."""

    # ── Context-manager helpers ─────────────────────────────────────────────

    def __enter__(self) -> "BaseConnector":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    # ── Convenience helpers shared by all connectors ────────────────────────

    @property
    def is_connected(self) -> bool:
        return self._connection is not None

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} "
            f"host={self.config.get('host')} "
            f"db={self.config.get('database')}>"
        )
