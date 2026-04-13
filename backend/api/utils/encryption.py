"""
api/utils/encryption.py
────────────────────────
Symmetric encryption of sensitive fields (passwords) using Fernet (AES-128-CBC + HMAC).

Design decision:
- A single application-level key stored in settings.ENCRYPTION_KEY.
- Auto-generates a key on first run if none is set (dev convenience only;
  production MUST set ENCRYPTION_KEY explicitly).
- All functions are intentionally pure (no Django imports) for easy testing.
"""

from __future__ import annotations

import logging
from cryptography.fernet import Fernet, InvalidToken

logger = logging.getLogger("api")

_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    """Lazily initialise the Fernet instance from Django settings."""
    global _fernet
    if _fernet is None:
        from django.conf import settings

        key = getattr(settings, "ENCRYPTION_KEY", "")
        if not key:
            # Dev-only: generate a key and warn loudly
            key = Fernet.generate_key().decode()
            logger.warning(
                "ENCRYPTION_KEY not set – generated ephemeral key. "
                "Set ENCRYPTION_KEY in your .env for production!"
            )
        if isinstance(key, str):
            key = key.encode()
        _fernet = Fernet(key)
    return _fernet


def encrypt(plaintext: str) -> str:
    """Return the Fernet-encrypted ciphertext of *plaintext* as a UTF-8 string."""
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    """
    Decrypt a Fernet ciphertext back to plaintext.

    Raises
    ------
    ValueError
        When the token is invalid or the key has changed.
    """
    try:
        return _get_fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Could not decrypt credential – invalid token or key mismatch.") from exc
