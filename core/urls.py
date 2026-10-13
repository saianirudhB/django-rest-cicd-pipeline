from django.urls import path

from core.views import healthz

app_name = "core"

urlpatterns = [
    path("", healthz, name="healthz"),
]
