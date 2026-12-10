"""Configuração do gunicorn para produção.

O container escuta em 0.0.0.0:8010 e o nginx faz o proxy. Se houver mais de um
worker, configure REDIS_URL: o throttling do DRF usa cache e, em memória, cada
worker teria a própria contagem.
"""

import multiprocessing
import os

bind = f"0.0.0.0:{os.getenv('PORT', '8010')}"
workers = int(os.getenv('GUNICORN_WORKERS', str(min(4, multiprocessing.cpu_count()))))
timeout = int(os.getenv('GUNICORN_TIMEOUT', '60'))
graceful_timeout = 30
keepalive = 5

accesslog = '-'
errorlog = '-'
loglevel = os.getenv('GUNICORN_LOG_LEVEL', 'info')

# Atrás de nginx/Traefik: confia no X-Forwarded-For do proxy.
forwarded_allow_ips = os.getenv('GUNICORN_FORWARDED_ALLOW_IPS', '*')
