"""
api/views/file_views.py
────────────────────────
GET  /api/files/          – list export files accessible to the user
GET  /api/files/<pk>/     – retrieve a specific file (owner/shared/admin)
POST /api/files/<pk>/share/ – share a file with other users
"""

from __future__ import annotations

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import NotFound

from api.models import ExportFile
from api.permissions import CanAccessFile, IsOwnerOrAdmin
from api.serializers import ExportFileSerializer, ShareFileSerializer


class ExportFileListView(APIView):
    """Returns files the requesting user can access (owned + shared + all for admin)."""

    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        is_admin = hasattr(request.user, "profile") and request.user.profile.is_admin
        if is_admin:
            files = ExportFile.objects.prefetch_related("shared_with").all()
        else:
            from django.db.models import Q
            files = ExportFile.objects.filter(
                Q(owner=request.user) | Q(shared_with=request.user)
            ).distinct().prefetch_related("shared_with")

        serializer = ExportFileSerializer(files, many=True, context={"request": request})
        return Response({"success": True, "data": serializer.data})


class ExportFileDetailView(APIView):
    permission_classes = (IsAuthenticated, CanAccessFile)

    def _get_file(self, pk: int, request: Request) -> ExportFile:
        try:
            f = ExportFile.objects.prefetch_related("shared_with").get(pk=pk)
        except ExportFile.DoesNotExist:
            raise NotFound("Export file not found.")
        self.check_object_permissions(request, f)
        return f

    def get(self, request: Request, pk: int) -> Response:
        f = self._get_file(pk, request)
        return Response({"success": True, "data": ExportFileSerializer(f, context={"request": request}).data})

    def delete(self, request: Request, pk: int) -> Response:
        """Only owner or admin may delete."""
        f = ExportFile.objects.get(pk=pk)
        # Re-use IsOwnerOrAdmin logic inline
        is_admin = hasattr(request.user, "profile") and request.user.profile.is_admin
        if f.owner != request.user and not is_admin:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only the owner or an admin can delete this file.")
        f.file_path.delete(save=False)
        f.delete()
        return Response({"success": True}, status=status.HTTP_204_NO_CONTENT)


class ShareFileView(APIView):
    """POST /api/files/<pk>/share/ – share with a list of usernames."""

    permission_classes = (IsAuthenticated, IsOwnerOrAdmin)

    def post(self, request: Request, pk: int) -> Response:
        try:
            f = ExportFile.objects.get(pk=pk)
        except ExportFile.DoesNotExist:
            raise NotFound("Export file not found.")
        self.check_object_permissions(request, f)

        serializer = ShareFileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usernames = serializer.validated_data["usernames"]

        users = User.objects.filter(username__in=usernames)
        found = set(users.values_list("username", flat=True))
        missing = set(usernames) - found

        f.shared_with.add(*users)

        return Response(
            {
                "success": True,
                "data": {
                    "shared_with": list(found),
                    "not_found": list(missing),
                },
            }
        )
