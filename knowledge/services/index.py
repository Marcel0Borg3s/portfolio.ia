"""Constrói o índice de conhecimento: seções -> chunks -> embeddings -> banco.

Diferença deliberada em relação ao ai_integ: em vez de um Chroma em disco, cada
trecho é uma linha em Chunk. O currículo gera poucas centenas de trechos, então
a busca vetorial roda em memória e o índice nunca fica dessincronizado do banco.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from typing import Iterable

from django.db import transaction
from django.utils import timezone

from knowledge.models import Chunk, IndexRun, KnowledgeSource
from knowledge.services import ai, config
from knowledge.services.documents import SourceBundle, SourceDocument, build_source_bundle
from knowledge.services.text import split_text

logger = logging.getLogger(__name__)


class KnowledgeIndexError(RuntimeError):
    """Não foi possível construir o índice."""


@dataclass(frozen=True)
class PreparedChunk:
    page: int | None
    content: str


@dataclass(frozen=True)
class PreparedSource:
    document: SourceDocument
    chunks: tuple[PreparedChunk, ...]


def prepare_sources(bundle: SourceBundle) -> list[PreparedSource]:
    """Divide cada seção em trechos, mantendo o número da página do PDF."""
    prepared: list[PreparedSource] = []
    for document in bundle.documents:
        chunks: list[PreparedChunk] = []
        for page in document.pages:
            for content in split_text(page.text):
                chunks.append(PreparedChunk(page=page.number, content=content))
        if chunks:
            prepared.append(PreparedSource(document=document, chunks=tuple(chunks)))
    return prepared


def index_signature(bundle: SourceBundle, embedding_model: str) -> str:
    """Assinatura do conjunto: muda quando o conteúdo ou o modelo mudam."""
    payload = '|'.join(
        [
            bundle.signature,
            embedding_model,
            str(config.CHUNK_SIZE),
            str(config.CHUNK_OVERLAP),
        ]
    )
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _last_successful_run() -> IndexRun | None:
    return IndexRun.objects.filter(status=IndexRun.STATUS_OK).order_by('-finished_at').first()


def _bundle_from_database() -> SourceBundle:
    return build_source_bundle()


def index_status() -> dict:
    """Estado atual do índice, para o painel do frontend."""
    bundle = _bundle_from_database()
    last_run = _last_successful_run()
    chunks = Chunk.objects.count()
    sources = KnowledgeSource.objects.count()
    model = ai.embedding_model_name()
    signature = index_signature(bundle, model)

    try:
        ai.api_key()
        ai.base_url()
        configured = True
    except ai.AIError:
        configured = False

    profile = ai.active_profile()
    return {
        'indexed': chunks > 0,
        'stale': chunks > 0 and last_run is not None and last_run.signature != signature,
        'sources': sources,
        'chunks': chunks,
        'embedding_model': model,
        'signature': signature,
        'sections': [
            {'kind': document.kind, 'title': document.title, 'chars': len(document.text)}
            for document in bundle.documents
        ],
        'warnings': list(bundle.warnings),
        'ai': {
            'configured': configured,
            'provider': profile.provider,
            'model': profile.model,
            'profile_from_database': profile.from_database,
        },
        'last_run': None
        if last_run is None
        else {
            'id': str(last_run.pk),
            'status': last_run.status,
            'sources': last_run.sources,
            'chunks': last_run.chunks,
            'embedding_model': last_run.embedding_model,
            'finished_at': last_run.finished_at.isoformat() if last_run.finished_at else None,
            'warning': last_run.warning,
        },
    }


def _create_run(signature: str, bundle: SourceBundle, params: dict) -> IndexRun:
    return IndexRun.objects.create(
        status=IndexRun.STATUS_RUNNING,
        embedding_model=ai.embedding_model_name(),
        signature=signature,
        params=params,
        warning='\n'.join(bundle.warnings),
    )


def _replace_index(prepared: Iterable[PreparedSource], vectors: list[list[float]]) -> tuple[int, int]:
    """Troca o índice inteiro numa transação: nunca fica meio construído."""
    sources: list[KnowledgeSource] = []
    chunks: list[Chunk] = []
    cursor = 0
    for item in prepared:
        document = item.document
        source = KnowledgeSource(
            kind=document.kind,
            ref=document.ref,
            title=document.title,
            content_hash=document.content_hash,
            chunk_count=len(item.chunks),
        )
        sources.append(source)
        for position, chunk in enumerate(item.chunks):
            chunks.append(
                Chunk(
                    source=source,
                    position=position,
                    page=chunk.page,
                    content=chunk.content,
                    embedding=vectors[cursor],
                )
            )
            cursor += 1

    with transaction.atomic():
        KnowledgeSource.objects.all().delete()
        KnowledgeSource.objects.bulk_create(sources)
        Chunk.objects.bulk_create(chunks, batch_size=200)
    return len(sources), len(chunks)


def reindex(force: bool = False) -> IndexRun:
    """Reconstrói o índice. Reaproveita a última execução se nada mudou."""
    bundle = _bundle_from_database()
    if not bundle.documents:
        raise KnowledgeIndexError(
            'Nenhuma seção de conhecimento encontrada. Cadastre o perfil, o currículo '
            'ou as seções do portfólio antes de indexar.'
        )

    embedding_model = ai.embedding_model_name()
    signature = index_signature(bundle, embedding_model)
    last_run = _last_successful_run()
    if not force and last_run is not None and last_run.signature == signature:
        return last_run

    prepared = prepare_sources(bundle)
    total_chunks = sum(len(item.chunks) for item in prepared)
    if total_chunks == 0:
        raise KnowledgeIndexError('Nenhum texto utilizável para indexar.')
    if total_chunks > config.MAX_INDEX_CHUNKS:
        raise KnowledgeIndexError(
            f'{total_chunks} trechos excedem o limite de {config.MAX_INDEX_CHUNKS}. '
            'Ajuste KNOWLEDGE_MAX_INDEX_CHUNKS ou reduza o conteúdo.'
        )

    run = _create_run(
        signature,
        bundle,
        params={
            'chunk_size': config.CHUNK_SIZE,
            'chunk_overlap': config.CHUNK_OVERLAP,
            'sections': [document.title for document in bundle.documents],
        },
    )

    try:
        texts = [chunk.content for item in prepared for chunk in item.chunks]
        vectors = ai.get_embedder().embed(texts)
        if len(vectors) != len(texts):
            raise KnowledgeIndexError('Quantidade de vetores diferente da quantidade de trechos.')
        sources_count, chunks_count = _replace_index(prepared, vectors)
    except ai.AIError as exc:
        run.status = IndexRun.STATUS_ERROR
        run.error = str(exc)
        run.finished_at = timezone.now()
        run.save(update_fields=['status', 'error', 'finished_at'])
        raise
    except Exception as exc:  # noqa: BLE001 - registra qualquer falha no run
        run.status = IndexRun.STATUS_ERROR
        run.error = f'{type(exc).__name__}: {exc}'
        run.finished_at = timezone.now()
        run.save(update_fields=['status', 'error', 'finished_at'])
        raise

    run.status = IndexRun.STATUS_OK
    run.sources = sources_count
    run.chunks = chunks_count
    run.finished_at = timezone.now()
    run.save(update_fields=['status', 'sources', 'chunks', 'finished_at'])
    logger.info('Índice reconstruído: %s fontes, %s trechos', sources_count, chunks_count)
    return run
