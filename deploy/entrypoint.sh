#!/bin/sh
# Sobe o backend em produção: aplica migrações, junta os estáticos e inicia o gunicorn.
set -e

tentativas=0
until python manage.py migrate --noinput; do
    tentativas=$((tentativas + 1))
    if [ "$tentativas" -ge 30 ]; then
        echo "banco indisponível após 30 tentativas; saindo para o orquestrador tentar de novo." >&2
        exit 1
    fi
    echo "banco indisponível (tentativa $tentativas); aguardando 3s..."
    sleep 3
done

python manage.py collectstatic --noinput

exec gunicorn core.wsgi:application -c deploy/gunicorn.conf.py
