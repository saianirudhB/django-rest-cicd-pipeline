from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def healthz(request):
    """
    Lightweight health check endpoint.

    Verifies the application can talk to the database, then returns 200.
    Intended for use by the deploy script / a load balancer target group
    health check -- it deliberately does not require authentication.
    """
    db_status = "ok"
    try:
        connection.ensure_connection()
    except Exception:  # pragma: no cover - defensive, exercised by infra only
        db_status = "unavailable"

    status_code = 200 if db_status == "ok" else 503
    return JsonResponse(
        {"status": "ok" if db_status == "ok" else "error", "database": db_status}, status=status_code
    )
