"""
api/views/data_views.py
────────────────────────
POST /api/extract/      – trigger a batch extraction
POST /api/submit-data/  – submit edited rows (dual storage)
GET  /api/jobs/         – list extraction jobs
"""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import NotFound, PermissionDenied

from api.models import DatabaseConnection, ExtractionJob
from api.permissions import IsOwnerOrAdmin
from api.serializers import (
    ExtractRequestSerializer,
    ExtractionJobSerializer,
    SubmitDataSerializer,
    SubmittedRecordSerializer,
)
from api.services.extraction_service import run_extraction
from api.services.submission_service import process_and_store


class ExtractView(APIView):
    """POST /api/extract/ — run a batch extraction against a configured connection."""

    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        serializer = ExtractRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        connection_id = serializer.validated_data["connection_id"]
        batch_size = serializer.validated_data["batch_size"]

        try:
            connection = DatabaseConnection.objects.get(pk=connection_id)
        except DatabaseConnection.DoesNotExist:
            raise NotFound("Connection not found.")

        # Enforce ownership
        if connection.owner != request.user and not (
            hasattr(request.user, "profile") and request.user.profile.is_admin
        ):
            raise PermissionDenied("You do not own this connection.")

        result = run_extraction(connection, batch_size, triggered_by=request.user)

        http_status = (
            status.HTTP_200_OK if result["status"] == "completed" else status.HTTP_400_BAD_REQUEST
        )
        return Response({"success": result["status"] == "completed", "data": result}, status=http_status)


class SubmitDataView(APIView):
    """POST /api/submit-data/ — persist user-edited rows to DB + file."""

    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        serializer = SubmitDataSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        connection_id = serializer.validated_data.get("connection_id")
        rows = serializer.validated_data["rows"]
        fmt = request.data.get("format", "json")
        if fmt not in ("json", "csv"):
            fmt = "json"

        connection = None
        if connection_id:
            try:
                connection = DatabaseConnection.objects.get(pk=connection_id)
            except DatabaseConnection.DoesNotExist:
                pass  # Allow submission without a connection

        result = process_and_store(
            rows=rows,
            submitted_by=request.user,
            connection=connection,
            fmt=fmt,
        )

        return Response(
            {"success": True, "data": result},
            status=status.HTTP_201_CREATED,
        )


class ExtractionJobListView(APIView):
    """GET /api/jobs/ — list extraction jobs for the current user."""

    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        is_admin = hasattr(request.user, "profile") and request.user.profile.is_admin
        if is_admin:
            jobs = ExtractionJob.objects.select_related("connection").all()[:100]
        else:
            jobs = ExtractionJob.objects.filter(triggered_by=request.user).select_related("connection")[:100]

        serializer = ExtractionJobSerializer(jobs, many=True)
        return Response({"success": True, "data": serializer.data})
