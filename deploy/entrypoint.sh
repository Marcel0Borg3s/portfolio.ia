#!/bin/sh
# Sobe o backend em produção: aplica migrações, junta os estáticos e inicia o gunicorn.
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec gunicorn core.wsgi:application -c deploy/gunicorn.conf.py
