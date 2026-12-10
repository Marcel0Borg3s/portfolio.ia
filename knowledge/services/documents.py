"""Monta as seções de conhecimento a partir do banco.

Regra: o currículo em arquivo (anexado ao Profile) e os dados estruturados
(experiências, formação, competências, projetos, certificações) viram uma
única base sobre a qual o assistente responde.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

from knowledge.models import KnowledgeSource
from knowledge.services.extract import extract_pages
from knowledge.services.text import clean_text, join_blocks


@dataclass(frozen=True)
class SourcePage:
    """Página do documento original (None quando o texto vem do banco)."""

    number: int | None
    text: str


@dataclass(frozen=True)
class SourceDocument:
    """Seção pronta para virar chunks."""

    kind: str
    ref: str
    title: str
    pages: tuple[SourcePage, ...]

    @property
    def text(self) -> str:
        return join_blocks(page.text for page in self.pages)

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(self.text.encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class SourceBundle:
    """Resultado da varredura do banco."""

    documents: tuple[SourceDocument, ...]
    warnings: tuple[str, ...]

    @property
    def signature(self) -> str:
        payload = '\n'.join(f'{doc.kind}|{doc.ref}|{doc.content_hash}' for doc in self.documents)
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _date_label(value) -> str:
    return f'{value:%m/%Y}' if value else 'sem data'


def _profile_document(profile) -> SourceDocument | None:
    blocks = [f'Dados pessoais:\n{profile.personal_data.strip()}']
    if profile.personal_show and profile.personal_show.strip():
        blocks.append(f'Apresentação profissional:\n{profile.personal_show.strip()}')
    text = join_blocks(blocks)
    if not text:
        return None
    return SourceDocument(
        kind=KnowledgeSource.KIND_PROFILE,
        ref=f'profile:{profile.pk}',
        title='Perfil profissional',
        pages=(SourcePage(number=None, text=text),),
    )


def _cv_document(profile, warnings: list[str]) -> SourceDocument | None:
    field = getattr(profile, 'cv_file', None)
    if not field:
        return None
    try:
        path = Path(field.path)
    except ValueError:  # arquivo sem storage local
        warnings.append('Currículo sem caminho local; seção ignorada.')
        return None

    try:
        pages = extract_pages(path)
    except Exception as exc:  # noqa: BLE001 - o índice não pode morrer por um anexo
        warnings.append(f'Currículo {field.name}: {exc}')
        return None

    return SourceDocument(
        kind=KnowledgeSource.KIND_CV,
        ref=f'cv:{profile.pk}',
        title=f'Currículo ({path.name})',
        pages=tuple(SourcePage(number=page.number, text=page.text) for page in pages),
    )


def _experience_documents() -> Iterator[SourceDocument]:
    from experience.models import Experience

    blocks = [
        f'Experiência profissional:\n{item.profissional_exp.strip()}'
        for item in Experience.objects.all()
        if item.profissional_exp and item.profissional_exp.strip()
    ]
    if blocks:
        yield SourceDocument(
            kind=KnowledgeSource.KIND_EXPERIENCE,
            ref='experience:all',
            title='Experiências profissionais',
            pages=(SourcePage(number=None, text=join_blocks(blocks)),),
        )


def _education_documents() -> Iterator[SourceDocument]:
    from education.models import Education

    blocks = []
    for item in Education.objects.all():
        if item.end_year:
            period = f'{item.start_year} a {item.end_year}'
        else:
            period = f'desde {item.start_year}'
        line = f'- {item.course}: {item.level}, {item.institution}, {period}.'
        if item.description and item.description.strip():
            line += f' {item.description.strip()}'
        blocks.append(line)
    if blocks:
        yield SourceDocument(
            kind=KnowledgeSource.KIND_EDUCATION,
            ref='education:all',
            title='Formação acadêmica',
            pages=(SourcePage(number=None, text='Formação acadêmica:\n' + join_blocks(blocks)),),
        )


def _skill_documents() -> Iterator[SourceDocument]:
    from skills.models import Skill

    blocks = []
    for item in Skill.objects.all():
        details = []
        if item.category and item.category.strip():
            details.append(f'categoria: {item.category.strip()}')
        if item.level and item.level.strip():
            details.append(f'nível: {item.level.strip()}')
        line = f'- {item.name}'
        if details:
            line += f' ({", ".join(details)})'
        if item.description and item.description.strip():
            line += f'. {item.description.strip()}'
        blocks.append(line)
    if blocks:
        yield SourceDocument(
            kind=KnowledgeSource.KIND_SKILL,
            ref='skill:all',
            title='Competências técnicas',
            pages=(SourcePage(number=None, text='Competências técnicas:\n' + join_blocks(blocks)),),
        )


def _project_documents() -> Iterator[SourceDocument]:
    from projects.models import Project

    blocks = []
    for item in Project.objects.all():
        line = f'- {item.title}: {item.description.strip()}'
        if item.technologies and item.technologies.strip():
            line += f' Tecnologias: {item.technologies.strip()}.'
        if item.repository_url:
            line += f' Repositório: {item.repository_url}.'
        if item.deploy_url:
            line += f' Deploy: {item.deploy_url}.'
        blocks.append(line)
    if blocks:
        yield SourceDocument(
            kind=KnowledgeSource.KIND_PROJECT,
            ref='project:all',
            title='Projetos',
            pages=(SourcePage(number=None, text='Projetos:\n' + join_blocks(blocks)),),
        )


def _certification_documents() -> Iterator[SourceDocument]:
    from certifications.models import Certification

    blocks = []
    for item in Certification.objects.all():
        line = f'- {item.name}, {item.issuer} ({_date_label(item.issue_date)}).'
        if item.description and item.description.strip():
            line += f' {item.description.strip()}'
        if item.credential_url:
            line += f' Credencial: {item.credential_url}.'
        blocks.append(line)
    if blocks:
        yield SourceDocument(
            kind=KnowledgeSource.KIND_CERTIFICATION,
            ref='certification:all',
            title='Certificações',
            pages=(SourcePage(number=None, text='Certificações:\n' + join_blocks(blocks)),),
        )


def build_source_bundle() -> SourceBundle:
    """Varre o banco e devolve as seções normalizadas + avisos."""
    from profile_cv.models import Profile

    warnings: list[str] = []
    documents: list[SourceDocument] = []
    for profile in Profile.objects.order_by('created_at'):
        profile_document = _profile_document(profile)
        if profile_document is not None:
            documents.append(profile_document)
        cv_document = _cv_document(profile, warnings)
        if cv_document is not None:
            documents.append(cv_document)

    documents.extend(_experience_documents())
    documents.extend(_education_documents())
    documents.extend(_skill_documents())
    documents.extend(_project_documents())
    documents.extend(_certification_documents())

    clean: list[SourceDocument] = []
    for document in documents:
        if clean_text(document.text):
            clean.append(document)
        else:
            warnings.append(f'Seção vazia ignorada: {document.title}')

    return SourceBundle(documents=tuple(clean), warnings=tuple(warnings))
