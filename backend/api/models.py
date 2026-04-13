"""
api/models.py
──────────────
Data models for the Data Connector Platform.

Design decisions:
- Passwords / sensitive credentials are stored ENCRYPTED via utils.encryption.
- DatabaseConnection uses a JSONField for flexible extra_config (SSL options, etc.)
- SubmittedRecord stores a single processed row; bulk insert is used in the service layer.
- ExportFile tracks every file written to /media/exports/ with owner + shared_with.
"""

from __future__ import annotations

from django.contrib.auth.models import User
from django.db import models


class Role(models.TextChoices):
    ADMIN = "admin", "Admin"
    USER = "user", "User"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)

    class Meta:
        verbose_name = "User Profile"

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role})"

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN


class DatabaseConnection(models.Model):
    """Stores a user-configured connection to an external database."""

    DB_TYPES = [
        ("postgresql", "PostgreSQL"),
        ("mysql", "MySQL"),
        ("mongodb", "MongoDB"),
        ("clickhouse", "ClickHouse"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="connections")
    name = models.CharField(max_length=255)
    db_type = models.CharField(max_length=50, choices=DB_TYPES)
    host = models.CharField(max_length=255)
    port = models.PositiveIntegerField()
    database = models.CharField(max_length=255)
    username = models.CharField(max_length=255)
    # Password stored as Fernet-encrypted ciphertext
    encrypted_password = models.TextField()
    # Extra config: SSL mode, collection name for Mongo, etc.
    extra_config = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("owner", "name")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.db_type})"


class ExtractionJob(models.Model):
    """Tracks a single batch-extraction run."""

    STATUS = [
        ("pending", "Pending"),
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    connection = models.ForeignKey(
        DatabaseConnection, on_delete=models.SET_NULL, null=True, related_name="jobs"
    )
    triggered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    batch_size = models.PositiveIntegerField(default=100)
    rows_extracted = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"Job #{self.pk} – {self.status}"


class SubmittedRecord(models.Model):
    """One processed row submitted by the user after inline editing."""

    job = models.ForeignKey(
        ExtractionJob, on_delete=models.CASCADE, null=True, blank=True, related_name="records"
    )
    submitted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    source_connection_name = models.CharField(max_length=255, blank=True)
    source_db_type = models.CharField(max_length=50, blank=True)
    data = models.JSONField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self) -> str:
        return f"Record #{self.pk} by {self.submitted_by}"


class ExportFile(models.Model):
    """Tracks every file written to /media/exports/."""

    FORMAT_CHOICES = [("json", "JSON"), ("csv", "CSV")]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="export_files")
    shared_with = models.ManyToManyField(
        User, blank=True, related_name="shared_export_files"
    )
    file_path = models.FileField(upload_to="exports/")
    file_format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default="json")
    source_connection_name = models.CharField(max_length=255, blank=True)
    source_db_type = models.CharField(max_length=50, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.file_path} ({self.owner})"
