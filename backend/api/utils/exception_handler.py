"""
api/utils/custom_exception_handler.py
──────────────────────────────────────
Normalises all DRF exceptions into a consistent JSON envelope:

    {
        "success": false,
        "error": {
            "code": "validation_error",
            "message": "...",
            "details": { ... }
        }
    }
"""

from __future__ import annotations

import logging

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger("api")


def custom_exception_handler(exc: Exception, context: dict) -> Response | None:
    response = exception_handler(exc, context)

    if response is None:
        # Unhandled exception – return 500
        logger.exception("Unhandled exception in view %s", context.get("view"))
        return Response(
            {
                "success": False,
                "error": {
                    "code": "server_error",
                    "message": "An unexpected error occurred.",
                    "details": {},
                },
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Normalise the error body
    original_data = response.data
    code = getattr(exc, "default_code", "error")

    if isinstance(original_data, dict):
        details = original_data
        # DRF often puts a top-level 'detail' key
        message = original_data.get("detail", str(exc))
    elif isinstance(original_data, list):
        details = {"errors": original_data}
        message = str(exc)
    else:
        details = {}
        message = str(original_data)

    response.data = {
        "success": False,
        "error": {
            "code": code,
            "message": str(message),
            "details": details,
        },
    }
    return response
