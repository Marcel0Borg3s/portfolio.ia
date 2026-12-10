"""Extração de texto de currículos (PDF, DOCX, TXT, MD)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from knowledge.services import config
from knowledge.services.text import clean_text


class UnsupportedDocumentError(RuntimeError):
    """Formato de arquivo não suportado."""


class EmptyDocumentError(RuntimeError):
    """Arquivo sem texto extraível (documento escaneado, por exemplo)."""


@dataclass(frozen=True)
class Page:
    """Uma página (PDF) ou o documento inteiro (DOCX/TXT) já normalizado."""

    number: int | None
    text: str


def _pdf_pages(path: Path) -> list[Page]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages: list[Page] = []
    for index, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if text:
            pages.append(Page(number=index, text=text))
    return pages


def _docx_pages(path: Path) -> list[Page]:
    from docx import Document

    document = Document(str(path))
    lines = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                lines.append(" | ".join(cells))
    text = clean_text("\n".join(lines))
    return [Page(number=None, text=text)] if text else []


def _text_pages(path: Path) -> list[Page]:
    text = clean_text(path.read_text(encoding="utf-8", errors="ignore"))
    return [Page(number=None, text=text)] if text else []


def extract_pages(path: str | Path) -> list[Page]:
    """Extrai as páginas de texto de um currículo."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in config.CV_SUFFIXES:
        raise UnsupportedDocumentError(
            f"Formato não suportado: {suffix or 'sem extensão'}. Use PDF, DOCX, TXT ou MD."
        )
    if not path.exists():
        raise UnsupportedDocumentError(f"Arquivo não encontrado: {path}")

    if suffix == ".pdf":
        pages = _pdf_pages(path)
    elif suffix == ".docx":
        pages = _docx_pages(path)
    else:
        pages = _text_pages(path)

    if not pages:
        raise EmptyDocumentError(
            f"Nenhum texto extraído de {path.name} (documento escaneado sem OCR?)."
        )
    return pages
