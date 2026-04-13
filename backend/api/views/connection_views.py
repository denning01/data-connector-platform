"""
api/views/connection_views.py
──────────────────────────────
CRUD + test-connection endpoints for DatabaseConnection.
Views are intentionally thin – all business logic lives in services/.
"""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models import DatabaseConnection
from api.permissions import IsOwnerOrAdmin
from api.serializers import DatabaseConnectionSerializer
from api.services.connection_service import get_user_connections, test_connection


class ConnectionListCreateView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        connections = get_user_connections(request.user)
        serializer = DatabaseConnectionSerializer(connections, many=True, context={"request": request})
        return Response({"success": True, "data": serializer.data})

    def post(self, request: Request) -> Response:
        serializer = DatabaseConnectionSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        connection = serializer.save()
        return Response(
            {"success": True, "data": DatabaseConnectionSerializer(connection, context={"request": request}).data},
            status=status.HTTP_201_CREATED,
        )


class ConnectionDetailView(APIView):
    permission_classes = (IsAuthenticated, IsOwnerOrAdmin)

    def _get_connection(self, pk: int, request: Request) -> DatabaseConnection:
        try:
            conn = DatabaseConnection.objects.get(pk=pk)
        except DatabaseConnection.DoesNotExist:
            from rest_framework.exceptions import NotFound
            raise NotFound("Connection not found.")
        self.check_object_permissions(request, conn)
        return conn

    def get(self, request: Request, pk: int) -> Response:
        conn = self._get_connection(pk, request)
        return Response({"success": True, "data": DatabaseConnectionSerializer(conn, context={"request": request}).data})

    def put(self, request: Request, pk: int) -> Response:
        conn = self._get_connection(pk, request)
        serializer = DatabaseConnectionSerializer(conn, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "data": serializer.data})

    def delete(self, request: Request, pk: int) -> Response:
        conn = self._get_connection(pk, request)
        conn.delete()
        return Response({"success": True}, status=status.HTTP_204_NO_CONTENT)


class TestConnectionView(APIView):
    permission_classes = (IsAuthenticated, IsOwnerOrAdmin)

    def post(self, request: Request, pk: int) -> Response:
        try:
            conn = DatabaseConnection.objects.get(pk=pk)
        except DatabaseConnection.DoesNotExist:
            from rest_framework.exceptions import NotFound
            raise NotFound("Connection not found.")
        self.check_object_permissions(request, conn)
        result = test_connection(conn)
        http_status = status.HTTP_200_OK if result["success"] else status.HTTP_400_BAD_REQUEST
        return Response({"success": result["success"], "data": result}, status=http_status)
