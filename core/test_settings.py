"""Settings para rodar a suíte de testes sem tocar no MySQL de desenvolvimento.

O usuário do banco de desenvolvimento não tem permissão de CREATE DATABASE, então
os testes usam SQLite em memória e IA determinística (nenhuma chamada de rede).

    uv run python manage.py test --settings=core.test_settings
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from core.settings import *  # noqa: F401,F403
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

KNOWLEDGE_FAKE_AI = True
MEDIA_ROOT = Path(tempfile.mkdtemp(prefix='portfolio-media-'))
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

# Credencial fictícia: o modo fake nunca chama a rede, mas o status reporta
# "configurado", que é o que o painel do recrutador mostra. Se o ambiente já
# trouxer chaves reais, elas são usadas (necessário para o LiveRagTests).
AI_API_KEY = os.getenv('AI_API_KEY') or os.getenv('API_KEY', '') or 'test-key'
AI_BASE_URL = os.getenv('AI_BASE_URL') or os.getenv('BASE_URL', '') or 'http://localhost:9999/v1'

# Sem throttling nos testes: o comportamento é validado em teste próprio.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    'DEFAULT_THROTTLE_RATES': {
        'knowledge-chat': '1000/min',
        'knowledge-chat-day': '1000/day',
        'knowledge-reindex': '1000/min',
        'knowledge-read': '1000/min',
    },
}
