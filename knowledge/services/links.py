"""Links públicos do currículo: ler no navegador (PDF) e baixar (PDF ou DOCX)."""

from __future__ import annotations

from django.urls import reverse

EMPTY = {
    'available': False,
    'filename': None,
    'formats': [],
    'view_url': None,
    'download_url': None,
    'pdf_view_url': None,
    'pdf_download_url': None,
}


def _filename(field_file) -> str:
    return field_file.name.rsplit('/', 1)[-1]


def cv_links(request, profile) -> dict:
    """URLs absolutas do currículo anexado ao perfil.

    ``view_url`` aponta para o PDF quando ele existe, porque é o único formato que o
    navegador e o celular do recrutador abrem na hora. ``download_url`` continua sendo o
    arquivo principal (o DOCX que alimenta o assistente), para quem quer editar.
    """
    if not profile:
        return dict(EMPTY)

    has_file = bool(getattr(profile, 'cv_file', None))
    has_pdf = bool(getattr(profile, 'cv_pdf', None))
    if not has_file and not has_pdf:
        return dict(EMPTY)

    base = reverse('profile-cv-file', kwargs={'pk': profile.pk})
    pdf_base = reverse('profile-cv-pdf', kwargs={'pk': profile.pk})
    file_url = request.build_absolute_uri(base) if request else base
    pdf_url = request.build_absolute_uri(pdf_base) if request else pdf_base

    main = profile.cv_file if has_file else profile.cv_pdf
    formats = [name for name, present in (('pdf', has_pdf), ('docx', has_file)) if present]

    return {
        'available': True,
        'filename': _filename(main),
        'formats': formats,
        'view_url': pdf_url if has_pdf else file_url,
        'download_url': f'{file_url}?download=1' if has_file else None,
        'pdf_view_url': pdf_url if has_pdf else None,
        'pdf_download_url': f'{pdf_url}?download=1' if has_pdf else None,
    }
