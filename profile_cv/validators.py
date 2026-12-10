"""Validação do conteúdo do arquivo do currículo.

Extensão sozinha não diz nada: um `.pdf` com HTML dentro seria aceito e servido
para o recrutador. Aqui conferimos a assinatura real do arquivo (magic bytes).
"""

from __future__ import annotations

from pathlib import Path

from django.core.exceptions import ValidationError

PDF_MAGIC = b'%PDF'
DOCX_MAGIC = b'PK\x03\x04'  # DOCX é um zip (OOXML)
TEXT_SUFFIXES = {'.txt', '.md'}


def validate_cv_content(value) -> None:
    """Recusa arquivo cujo conteúdo não corresponde à extensão declarada."""
    if not value:
        return

    suffix = Path(getattr(value, 'name', '') or '').suffix.lower()

    try:
        value.seek(0)
        head = value.read(8)
        value.seek(0)
    except (AttributeError, OSError, ValueError):
        # Storage sem leitura direta: a validação de extensão já foi feita.
        return

    if suffix == '.pdf' and not head.startswith(PDF_MAGIC):
        raise ValidationError('O arquivo não é um PDF válido, apesar da extensão .pdf.')

    if suffix == '.docx' and not head.startswith(DOCX_MAGIC):
        raise ValidationError('O arquivo não é um DOCX válido, apesar da extensão .docx.')

    if suffix in TEXT_SUFFIXES and b'\x00' in head:
        raise ValidationError('O arquivo de texto contém dados binários.')
