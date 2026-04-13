"""
api/permissions.py
───────────────────
Custom DRF permission classes implementing Role-Based Access Control.

Rules:
  - IsAdmin          : user.profile.role == 'admin'
  - IsOwnerOrAdmin   : object.owner == request.user OR is admin
  - CanAccessFile    : owner, shared_with, or admin
"""

from __future__ import annotations

from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.request import Request
from rest_framework.views import APIView

from .models import ExportFile


def _is_admin(request: Request) -> bool:
    return (
        hasattr(request.user, "profile")
        and request.user.profile.role == "admin"
    )


class IsAdmin(BasePermission):
    """Grants access only to users with the 'admin' role."""

    message = "Admin role required."

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(request.user and request.user.is_authenticated and _is_admin(request))


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission.
    Grants access when the requesting user owns the object or is an admin.
    The model must have an `owner` ForeignKey to User.
    """

    message = "You do not have permission to access this resource."

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request: Request, view: APIView, obj) -> bool:
        if _is_admin(request):
            return True
        owner = getattr(obj, "owner", None)
        return owner == request.user


class CanAccessFile(BasePermission):
    """
    Grants access to an ExportFile when the user is:
      - the owner
      - listed in shared_with
      - an admin
    """

    message = "You do not have access to this file."

    def has_permission(self, request: Request, view: APIView) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request: Request, view: APIView, obj: ExportFile) -> bool:
        if _is_admin(request):
            return True
        if obj.owner == request.user:
            return True
        return obj.shared_with.filter(pk=request.user.pk).exists()
