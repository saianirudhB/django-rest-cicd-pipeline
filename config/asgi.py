"""
ASGI config for the config project.

Exposes the ASGI callable as a module-level variable named ``application``.
Not used by the current deployment (gunicorn/WSGI), provided for
completeness / future use with an ASGI server such as uvicorn.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_asgi_application()
