"""
Shared DRF exception handling.

Keeps API error responses in a consistent, predictable shape
(``{"detail": ...}`` or ``{"detail": ..., "errors": {...}}``) instead of
leaking framework-specific tracebacks or inconsistent payloads to clients.
This is the one place error formatting is handled -- individual views and
serializers rely on DRF's normal validation/exception flow and do not need
their own try/except blocks.
"""

from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        # Not a DRF-recognised exception (e.g. an unhandled server error).
        # Let Django's default 500 handling take over rather than masking it.
        return None

    detail = response.data
    if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
        # Already a simple {"detail": "..."} shape (e.g. NotAuthenticated).
        payload = {"detail": detail["detail"]}
    else:
        # Validation errors: field -> [messages]. Normalise under "errors".
        payload = {"detail": "Request could not be processed.", "errors": detail}

    return Response(payload, status=response.status_code)
