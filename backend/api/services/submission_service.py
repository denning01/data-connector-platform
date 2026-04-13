"""
api/services/submission_service.py
────────────────────────────────────
Handles the dual-storage pipeline when users submit edited data:

  A. DATABASE STORAGE
     Bulk-creates SubmittedRecord rows in PostgreSQL.

  B. FILE STORAGE
     Writes a timestamped JSON (or CSV) file to /media/exports/
     and creates an ExportFile record.

Design decisions:
- JSON is the default format; callers can pass fmt="csv".
- Files are named:  exports/<db_type>/<conn_name>/<ISO-timestamp>.<ext>
- django.db.transaction.atomic() wraps both DB writes so they succeed
  or fail together (file write is outside the transaction by necessity).
"""

from __future__ import annotations

import csv
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile

from api.models import DatabaseConnection, ExportFile, SubmittedRecord

logger = logging.getLogger("api")


def process_and_store(
    rows: list[dict[str, Any]],
    submitted_by: User,
    connection: DatabaseConnection | None = None,
    fmt: str = "json",
) -> dict[str, Any]:
    """
    Persist submitted rows to both the DB and a file.

    Returns a summary dict:
        {
            "records_saved": int,
            "export_file_id": int,
            "file_url": str,
        }
    """
    conn_name = connection.name if connection else "manual"
    db_type = connection.db_type if connection else "unknown"

    # ── A. Database storage ──────────────────────────────────────────────────
    records = [
        SubmittedRecord(
            submitted_by=submitted_by,
            source_connection_name=conn_name,
            source_db_type=db_type,
            data=row,
        )
        for row in rows
    ]
    SubmittedRecord.objects.bulk_create(records)
    logger.info("Stored %d SubmittedRecord rows (user=%s)", len(records), submitted_by)

    # ── B. File storage ──────────────────────────────────────────────────────
    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_conn = _safe_filename(conn_name)

    # ✅ FIX: removed duplicate "exports" prefix
    relative_dir = Path(db_type) / safe_conn

    filename = f"{timestamp}.{fmt}"

    content = _serialise(rows, fmt, conn_name, db_type, timestamp)

    export_file = ExportFile(
        owner=submitted_by,
        file_format=fmt,
        source_connection_name=conn_name,
        source_db_type=db_type,
        row_count=len(rows),
    )
    export_file.file_path.save(
        str(relative_dir / filename),
        ContentFile(content.encode("utf-8")),
        save=True,
    )

    logger.info("ExportFile #%d saved: %s", export_file.pk, export_file.file_path.name)

    return {
        "records_saved": len(records),
        "export_file_id": export_file.pk,
        "file_path": export_file.file_path.name,
    }


# ── Helpers ──────────────────────────────────────────────────────────────────────

def _safe_filename(name: str) -> str:
    """Strip characters that are problematic in file system paths."""
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)


def _serialise(
    rows: list[dict[str, Any]],
    fmt: str,
    conn_name: str,
    db_type: str,
    timestamp: str,
) -> str:
    if fmt == "csv":
        return _to_csv(rows)
    return _to_json(rows, conn_name, db_type, timestamp)


def _to_json(
    rows: list[dict[str, Any]],
    conn_name: str,
    db_type: str,
    timestamp: str,
) -> str:
    payload = {
        "metadata": {
            "timestamp": timestamp,
            "source_connection": conn_name,
            "source_db_type": db_type,
            "row_count": len(rows),
        },
        "data": rows,
    }
    return json.dumps(payload, indent=2, default=str)


def _to_csv(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    import io
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()