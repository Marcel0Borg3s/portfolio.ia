"""Clientes de IA (embeddings e chat) e perfil ativo de configuração.

Usa o mesmo endpoint compatível com OpenAI do ai_integ, lido de variáveis de
ambiente, e reaproveita o model AIConfiguration para prompt, temperatura e
limite de tokens.
"""

from __future__ import annotations

import hashlib
import math
import os
import uuid
from dataclasses import dataclass
from functools import lru_cache
from typing import Sequence

from django.conf import settings

from knowledge.services import config


class AIError(RuntimeError):
    """Falha ao falar com o provedor de IA (credencial ausente, rede, etc.)."""


def fake_ai_enabled() -> bool:
    """Modo determinístico para testes e execução offline."""
    return bool(getattr(settings, 'KNOWLEDGE_FAKE_AI', False))


def api_key() -> str:
    key = getattr(settings, 'AI_API_KEY', '') or os.getenv('API_KEY', '')
    if not key:
        raise AIError(
            'AI_API_KEY ausente. Defina no .env (a mesma chave usada no ai_integ).'
        )
    return key


def base_url() -> str:
    url = getattr(settings, 'AI_BASE_URL', '') or os.getenv('BASE_URL', '')
    if not url:
        raise AIError('AI_BASE_URL ausente. Defina no .env (ex.: https://opencode.ai/inference/go/openai/v1).')
    return url


def embedding_model_name() -> str:
    return getattr(settings, 'EMBEDDING_MODEL', '') or os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')


def chat_model_name() -> str:
    return getattr(settings, 'AI_MODEL', '') or os.getenv('AI_MODEL', 'deepseek-v4.1-flash')


def _headers() -> dict[str, str]:
    return {
        'User-Agent': 'portfolio-ia/1.0',
        'x-opencode-session': str(uuid.uuid4()),
    }


def _client():
    from openai import OpenAI

    return OpenAI(api_key=api_key(), base_url=base_url(), default_headers=_headers())


def normalize_vector(vector: Sequence[float]) -> list[float]:
    """Vetor unitário: similaridade de cosseno vira produto escalar."""
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return [0.0 for _ in vector]
    return [value / norm for value in vector]


class Embedder:
    """Interface do gerador de vetores."""

    model_name: str = ''

    def embed(self, texts: Sequence[str]) -> list[list[float]]:  # pragma: no cover - interface
        raise NotImplementedError


class OpenAIEmbedder(Embedder):
    """Embeddings do endpoint compatível com OpenAI, em lotes."""

    def __init__(self) -> None:
        self.model_name = embedding_model_name()
        self._client = _client()

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), config.EMBED_BATCH):
            batch = list(texts[start : start + config.EMBED_BATCH])
            try:
                response = self._client.embeddings.create(model=self.model_name, input=batch)
            except Exception as exc:  # noqa: BLE001 - traduz para erro de domínio
                raise AIError(f'Falha ao gerar embeddings: {type(exc).__name__}: {exc}') from exc
            ordered = sorted(response.data, key=lambda item: item.index)
            vectors.extend(normalize_vector(item.embedding) for item in ordered)
        return vectors


class HashEmbedder(Embedder):
    """Bag-of-words hash determinístico: sem rede, bom o bastante para testes."""

    model_name = 'hash-embedder-v1'

    def __init__(self, dimensions: int | None = None) -> None:
        self.dimensions = dimensions or config.FAKE_AI_DIM

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vector = [0.0] * self.dimensions
            for word in text.lower().split():
                token = word.strip('.,;:()[]"\'!?/')
                if len(token) < 3:
                    continue
                digest = hashlib.sha256(token.encode('utf-8')).digest()
                index = int.from_bytes(digest[:4], 'big') % self.dimensions
                vector[index] += 1.0
            vectors.append(normalize_vector(vector))
        return vectors


@lru_cache(maxsize=4)
def _embedder_for(fake: bool) -> Embedder:
    return HashEmbedder() if fake else OpenAIEmbedder()


def get_embedder() -> Embedder:
    return _embedder_for(fake_ai_enabled())


class LanguageModel:
    """Interface do modelo de chat."""

    model_name: str = ''

    def complete(self, messages: list[dict[str, str]], **options) -> str:  # pragma: no cover
        raise NotImplementedError


class OpenAIChatModel(LanguageModel):
    def __init__(self, model: str | None = None, temperature: float = 0.0, max_tokens: int = 2000) -> None:
        self.model_name = model or chat_model_name()
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._client = _client()

    def complete(self, messages: list[dict[str, str]], **options) -> str:
        payload = {
            'model': self.model_name,
            'messages': messages,
            'temperature': options.get('temperature', self.temperature),
            'max_tokens': options.get('max_tokens', self.max_tokens),
        }
        try:
            response = self._client.chat.completions.create(**payload)
        except Exception as exc:  # noqa: BLE001 - traduz para erro de domínio
            raise AIError(f'Falha ao consultar o modelo: {type(exc).__name__}: {exc}') from exc
        message = response.choices[0].message
        return (message.content or '').strip()


class EchoChatModel(LanguageModel):
    """Modelo falso: devolve o contexto, o suficiente para exercitar o fluxo."""

    model_name = 'echo-model'

    def complete(self, messages: list[dict[str, str]], **options) -> str:
        last = messages[-1]['content'] if messages else ''
        if 'ÚLTIMA PERGUNTA:' in last:
            return last.split('ÚLTIMA PERGUNTA:', 1)[1].strip().splitlines()[0]
        if 'CONTEXTO:' in last:
            context = last.split('CONTEXTO:', 1)[1].split('PERGUNTA:', 1)[0].strip()
            return f'Com base no currículo: {context[:300]}'
        return 'Resposta simulada.'


@dataclass(frozen=True)
class ActiveProfile:
    """Parâmetros efetivos da IA, vindos do AIConfiguration quando existir."""

    model: str
    temperature: float
    max_tokens: int
    system_prompt: str
    instructions: str
    provider: str
    from_database: bool


def active_profile() -> ActiveProfile:
    from aiconfiguration.models import AIConfiguration

    configuration = AIConfiguration.objects.filter(is_active=True).order_by('name').first()
    if configuration is None:
        return ActiveProfile(
            model=chat_model_name(),
            temperature=0.0,
            max_tokens=int(os.getenv('AI_MAX_TOKENS', '2000')),
            system_prompt='',
            instructions='',
            provider='openai-compatible',
            from_database=False,
        )
    return ActiveProfile(
        model=configuration.model_name or chat_model_name(),
        temperature=float(configuration.temperature or 0.0),
        max_tokens=int(configuration.max_tokens or 1000),
        system_prompt=configuration.system_prompt or '',
        instructions=configuration.instructions or '',
        provider=configuration.provider,
        from_database=True,
    )


def get_language_model(profile: ActiveProfile | None = None) -> LanguageModel:
    if fake_ai_enabled():
        return EchoChatModel()
    profile = profile or active_profile()
    return OpenAIChatModel(
        model=profile.model,
        temperature=profile.temperature,
        max_tokens=profile.max_tokens,
    )
