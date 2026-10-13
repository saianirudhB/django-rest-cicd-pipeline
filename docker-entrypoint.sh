#!/bin/sh
# Entrypoint run on every container start (local docker-compose and on
# EC2 in production). Applies database migrations and collects static
# files before handing off to the CMD (gunicorn), so a deploy never
# serves traffic against a stale schema or missing static assets.
set -e

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput --clear

exec "$@"
