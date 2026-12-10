"""Busca híbrida sobre os trechos indexados.

Três canais, como no ai_integ:
    1. similaridade de cosseno sobre os embeddings (semântica);
    2. sobreposição lexical com peso IDF (termos raros e nomes próprios);
    3. casamento literal de expressões da pergunta, ignorando hífen e acento.
Fusão por Reciprocal Rank Fusion; um trecho só é aceito se estiver perto no
espaço vetorial, cobrir boa parte dos termos relevantes ou conter uma expressão
literal da pergunta.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Sequence

from knowledge.services import config
from knowledge.services.text import normalize_for_phrase, query_phrases, stem_tokens


@dataclass(frozen=True)
class Candidate:
    """Trecho pronto para busca, desacoplado do ORM."""

    id: str
    content: str
    title: str
    kind: str
    ref: str
    page: int | None = None


@dataclass(frozen=True)
class Hit:
    """Trecho recuperado, com as métricas que explicam a escolha."""

    candidate: Candidate
    distance: float | None
    coverage: float
    phrase: int
    score: float


@dataclass
class _Scored:
    candidate: Candidate
    vector: Sequence[float]
    distance: float | None = None
    coverage: float = 0.0
    phrase: int = 0
    rrf: float = 0.0
    tokens: set[str] = field(default_factory=set)


def cosine_distance(a: Sequence[float], b: Sequence[float]) -> float:
    """Distância de cosseno para vetores já normalizados."""
    if len(a) != len(b) or not a:
        return 1.0
    dot = sum(left * right for left, right in zip(a, b, strict=True))
    return 1.0 - max(min(dot, 1.0), -1.0)


class HybridRetriever:
    """Índice em memória construído a partir dos trechos do banco."""

    def __init__(self, candidates: Sequence[Candidate], embeddings: Sequence[Sequence[float]]) -> None:
        self._scored: list[_Scored] = [
            _Scored(
                candidate=candidate,
                vector=vector,
                tokens=stem_tokens(candidate.content),
            )
            for candidate, vector in zip(candidates, embeddings, strict=False)
        ]
        self._normalized = [normalize_for_phrase(item.candidate.content) for item in self._scored]

        document_frequency: dict[str, int] = {}
        for item in self._scored:
            for token in item.tokens:
                document_frequency[token] = document_frequency.get(token, 0) + 1
        total = max(len(self._scored), 1)
        self._idf = {
            token: math.log(1 + total / count) for token, count in document_frequency.items()
        }
        self._unknown_idf = math.log(1 + total)

    @classmethod
    def from_database(cls) -> 'HybridRetriever':
        from knowledge.models import Chunk

        rows = list(
            Chunk.objects.select_related('source').order_by('source__kind', 'source__title', 'position')
        )
        candidates = [
            Candidate(
                id=str(row.pk),
                content=row.content,
                title=row.source.title,
                kind=row.source.kind,
                ref=row.source.ref,
                page=row.page,
            )
            for row in rows
        ]
        return cls(candidates, [row.embedding for row in rows])

    def __len__(self) -> int:
        return len(self._scored)

    @property
    def candidates(self) -> list[Candidate]:
        return [item.candidate for item in self._scored]

    def _weight(self, token: str) -> float:
        return self._idf.get(token, self._unknown_idf)

    def lexical_scores(self, query_tokens: set[str]) -> list[tuple[float, int]]:
        total_weight = sum(self._weight(token) for token in query_tokens)
        if total_weight <= 0:
            return []
        scores: list[tuple[float, int]] = []
        for index, item in enumerate(self._scored):
            shared = query_tokens & item.tokens
            if not shared:
                continue
            weight = sum(self._weight(token) for token in shared)
            scores.append((weight / total_weight, index))
        return scores

    def coverage(self, query_tokens: set[str], candidate: Candidate) -> float:
        total_weight = sum(self._weight(token) for token in query_tokens)
        if total_weight <= 0:
            return 0.0
        shared = query_tokens & stem_tokens(candidate.content)
        return sum(self._weight(token) for token in shared) / total_weight

    def search(self, question: str, query_vector: Sequence[float] | None = None) -> list[Hit]:
        """Trechos relevantes para a pergunta, dos mais fortes para os mais fracos."""
        query_tokens = stem_tokens(question)
        if not query_tokens:
            return []

        phrases = query_phrases(question)
        fused: dict[int, _Scored] = {}

        if query_vector:
            ranked = sorted(
                range(len(self._scored)),
                key=lambda index: cosine_distance(query_vector, self._scored[index].vector),
            )
            for rank, index in enumerate(ranked[: config.CANDIDATE_K]):
                item = fused.setdefault(index, self._scored[index])
                item.distance = cosine_distance(query_vector, item.vector)
                item.rrf += 1.0 / (config.RRF_K + rank + 1)

        lexical_hits = sorted(
            self.lexical_scores(query_tokens), key=lambda pair: (-pair[0], pair[1])
        )
        for rank, (coverage, index) in enumerate(lexical_hits[: config.LEXICAL_K]):
            item = fused.setdefault(index, self._scored[index])
            item.coverage = coverage
            item.rrf += 1.0 / (config.RRF_K + rank + 1)

        for index, normalized in enumerate(self._normalized):
            for phrase in phrases:
                if phrase in normalized:
                    item = fused.setdefault(index, self._scored[index])
                    item.phrase = len(phrase.split())
                    item.rrf += 1.0 / (config.RRF_K + 1)
                    break

        accepted: list[tuple[int, float, _Scored]] = []
        for item in fused.values():
            close = item.distance is not None and item.distance <= config.MAX_DISTANCE
            if not (close or item.phrase or item.coverage >= config.LEXICAL_MIN_COVERAGE):
                continue
            accepted.append((item.phrase, item.rrf, item))

        accepted.sort(key=lambda triple: (-triple[0], -triple[1]))
        return [
            Hit(
                candidate=item.candidate,
                distance=item.distance,
                coverage=item.coverage,
                phrase=item.phrase,
                score=item.rrf,
            )
            for _phrase, _rrf, item in accepted[: config.TOP_K]
        ]


class EmptyIndexError(RuntimeError):
    """Índice vazio: nada para recuperar."""
