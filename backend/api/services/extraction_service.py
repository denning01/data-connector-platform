"""
api/services/extraction_service.py
────────────────────────────────────
Orchestrates the batch-extraction pipeline:
  1. Create an ExtractionJob record (status=running)
  2. Build connector config and open connection
  3. Fetch a batch of rows
  4. Mark job as completed (or failed)
  5. Return rows + job metadata to the view

Design decision: extraction is synchronous in this implementation.
A production system would push jobs to Celery; the ExtractionJob model
already tracks status/timestamps to support that migration.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from django.contrib.auth.models import User

from api.models import DatabaseConnection, ExtractionJob
from api.services.connection_service import build_connector_config
from connectors.factory import ConnectorFactory

logger = logging.getLogger("api")


def run_extraction(
    connection: DatabaseConnection,
    batch_size: int,
    triggered_by: User,
) -> dict[str, Any]:
    """
    Execute one extraction batch and return a result dict:

        {
            "job_id": int,
            "rows": [ {...}, ... ],
            "rows_extracted": int,
            "status": "completed" | "failed",
            "error": str | None,
        }
    """
    job = ExtractionJob.objects.create(
        connection=connection,
        triggered_by=triggered_by,
        batch_size=batch_size,
        status="running",
    )
    logger.info("ExtractionJob #%d started (connection=%s, batch=%d)", job.pk, connection.name, batch_size)

    config = build_connector_config(connection)
    rows: list[dict[str, Any]] = []

    try:
        connector = ConnectorFactory.create(connection.db_type, config)
        with connector:
            rows = connector.fetch_batch(batch_size)

        job.status = "completed"
        job.rows_extracted = len(rows)
        job.completed_at = datetime.now(tz=timezone.utc)
        job.save(update_fields=["status", "rows_extracted", "completed_at"])
        logger.info("ExtractionJob #%d completed – %d rows", job.pk, len(rows))

        return {
            "job_id": job.pk,
            "rows": rows,
            "rows_extracted": len(rows),
            "status": "completed",
            "error": None,
        }

    except Exception as exc:  # noqa: BLE001
        job.status = "failed"
        job.error_message = str(exc)
        job.completed_at = datetime.now(tz=timezone.utc)
        job.save(update_fields=["status", "error_message", "completed_at"])
        logger.error("ExtractionJob #%d failed: %s", job.pk, exc)

        return {
            "job_id": job.pk,
            "rows": [],
            "rows_extracted": 0,
            "status": "failed",
            "error": str(exc),
        }
