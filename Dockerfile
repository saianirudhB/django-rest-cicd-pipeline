# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Stage 1: builder
#   Compiles wheels for all Python dependencies (including anything that
#   needs a C compiler, e.g. psycopg2) in a throwaway layer so the final
#   image never carries build tools (gcc, headers, apt caches).
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS builder

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# ---------------------------------------------------------------------------
# Stage 2: runtime
#   Slim final image: only the runtime C library (libpq5, no -dev headers),
#   pre-built wheels installed from the builder stage, and a non-root user.
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

ARG APP_HOME=/app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system django && useradd --system --gid django --home ${APP_HOME} django

WORKDIR ${APP_HOME}

COPY --from=builder /wheels /wheels
COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

COPY . .

RUN mkdir -p staticfiles \
    && chown -R django:django ${APP_HOME}

USER django

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl --fail http://localhost:8000/healthz || exit 1

# collectstatic is run at container start (not build time) via the
# entrypoint below, because it needs STATIC_ROOT to be writable by the
# final container user and doesn't require secrets/DB access.
COPY --chown=django:django docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod +x /app/docker-entrypoint.sh

ENTRYPOINT ["/app/docker-entrypoint.sh"]

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "30"]
