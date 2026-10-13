"""
URL configuration for the config project.

API routes are namespaced per app and versioned under /api/.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", include("core.urls")),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("tasks.urls")),
]
