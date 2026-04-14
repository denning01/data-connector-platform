from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.views.static import serve
from rest_framework_simplejwt.views import TokenRefreshView
from api.views.auth_views import LoginView, RegisterView, MeView

urlpatterns = [
    path("admin/", admin.site.urls),
    # Auth
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/register/", RegisterView.as_view(), name="register"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/auth/me/", MeView.as_view(), name="me"),
    # API
    path("api/", include("api.urls")),
    # Media files – served in all environments (DEBUG=True or False).
    # For production at scale, replace with nginx X-Accel-Redirect.
    re_path(
        r"^media/(?P<path>.*)$",
        serve,
        {"document_root": settings.MEDIA_ROOT},
        name="media",
    ),
]