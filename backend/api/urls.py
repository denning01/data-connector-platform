from django.urls import path
from api.views import (
    ConnectionListCreateView, ConnectionDetailView, TestConnectionView,
    ExtractView, SubmitDataView, ExtractionJobListView,
    ExportFileListView, ExportFileDetailView, ShareFileView,
)

urlpatterns = [
    # ── Connections ──────────────────────────────────────────────────────────
    path("connections/", ConnectionListCreateView.as_view(), name="connection-list"),
    path("connections/<int:pk>/", ConnectionDetailView.as_view(), name="connection-detail"),
    path("connections/<int:pk>/test/", TestConnectionView.as_view(), name="connection-test"),

    # ── Data pipeline ────────────────────────────────────────────────────────
    path("extract/", ExtractView.as_view(), name="extract"),
    path("submit-data/", SubmitDataView.as_view(), name="submit-data"),
    path("jobs/", ExtractionJobListView.as_view(), name="job-list"),

    # ── Export files ─────────────────────────────────────────────────────────
    path("files/", ExportFileListView.as_view(), name="file-list"),
    path("files/<int:pk>/", ExportFileDetailView.as_view(), name="file-detail"),
    path("files/<int:pk>/share/", ShareFileView.as_view(), name="file-share"),
]
