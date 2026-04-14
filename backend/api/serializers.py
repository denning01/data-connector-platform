"""
api/serializers.py
───────────────────
All DRF serializers for the Data Connector Platform.

Design decisions:
- Passwords are never returned in responses (write_only=True).
- DatabaseConnectionSerializer decrypts the stored password on CREATE
  so the service layer never has to touch encryption directly.
- SubmittedRecordSerializer accepts a list payload via ListSerializer
  so we can bulk-insert with a single API call.
"""

from __future__ import annotations

from django.contrib.auth.models import User
from rest_framework import serializers

from .models import DatabaseConnection, ExtractionJob, SubmittedRecord, ExportFile, UserProfile
from .utils.encryption import encrypt


# ── Auth ────────────────────────────────────────────────────────────────────────

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=["admin", "user"], default="user", write_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "role")

    def create(self, validated_data: dict) -> User:
        role = validated_data.pop("role", "user")
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
        )
        UserProfile.objects.create(user=user, role=role)
        return user


class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "role")

    def get_role(self, obj: User) -> str:
        return getattr(obj, "profile", None) and obj.profile.role or "user"


# ── Connections ─────────────────────────────────────────────────────────────────

class DatabaseConnectionSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    owner = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = DatabaseConnection
        fields = (
            "id", "name", "db_type", "host", "port", "database",
            "username", "password", "extra_config", "owner",
            "created_at", "updated_at",
        )
        read_only_fields = ("id", "owner", "created_at", "updated_at")

    def create(self, validated_data: dict) -> DatabaseConnection:
        password = validated_data.pop("password")
        validated_data["encrypted_password"] = encrypt(password)
        validated_data["owner"] = self.context["request"].user
        return DatabaseConnection.objects.create(**validated_data)

    def update(self, instance: DatabaseConnection, validated_data: dict) -> DatabaseConnection:
        if "password" in validated_data:
            instance.encrypted_password = encrypt(validated_data.pop("password"))
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


# ── Extraction ──────────────────────────────────────────────────────────────────

class ExtractRequestSerializer(serializers.Serializer):
    connection_id = serializers.IntegerField()
    batch_size = serializers.IntegerField(min_value=1, max_value=10_000, default=100)


class ExtractionJobSerializer(serializers.ModelSerializer):
    connection_name = serializers.SerializerMethodField()
    db_type = serializers.SerializerMethodField()

    class Meta:
        model = ExtractionJob
        fields = (
            "id", "connection_name", "db_type", "status", "batch_size",
            "rows_extracted", "error_message", "started_at", "completed_at",
        )

    def get_connection_name(self, obj: ExtractionJob) -> str:
        return obj.connection.name if obj.connection else ""

    def get_db_type(self, obj: ExtractionJob) -> str:
        return obj.connection.db_type if obj.connection else ""


# ── Data Submission ─────────────────────────────────────────────────────────────

class SubmitDataSerializer(serializers.Serializer):
    """
    Accepts:
        {
            "connection_id": 1,
            "rows": [ {"col": "val", ...}, ... ]
        }
    """
    connection_id = serializers.IntegerField(required=False, allow_null=True)
    rows = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
        max_length=10_000,
    )

    def validate_rows(self, rows: list[dict]) -> list[dict]:
        for i, row in enumerate(rows):
            if not isinstance(row, dict):
                raise serializers.ValidationError(
                    f"Row {i} must be an object, got {type(row).__name__}"
                )
        return rows


class SubmittedRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubmittedRecord
        fields = (
            "id", "source_connection_name", "source_db_type",
            "data", "submitted_at",
        )


# ── Export Files ────────────────────────────────────────────────────────────────

class ExportFileSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    shared_with_usernames = serializers.SerializerMethodField()

    class Meta:
        model = ExportFile
        fields = (
            "id", "file_url", "file_format", "source_connection_name",
            "source_db_type", "row_count", "created_at",
            "shared_with_usernames",
        )

    def get_file_url(self, obj: ExportFile) -> str:
        if not obj.file_path:
            return ""
        import os as _os
        api_base = _os.environ.get("NEXT_PUBLIC_API_URL", "").rstrip("/")
        if not api_base:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.file_path.url)
            return ""
        return f"{api_base}{obj.file_path.url}"

    def get_shared_with_usernames(self, obj: ExportFile) -> list[str]:
        return list(obj.shared_with.values_list("username", flat=True))


class ShareFileSerializer(serializers.Serializer):
    usernames = serializers.ListField(child=serializers.CharField(), min_length=1)
