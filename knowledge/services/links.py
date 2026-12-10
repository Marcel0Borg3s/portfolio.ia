"""Links públicos do currículo: visualizar no navegador e baixar."""

from __future__ import annotations

from django.urls import reverse


def cv_links(request, profile) -> dict:
    """URLs absolutas do currículo anexado ao perfil."""
    has_file = bool(profile and getattr(profile, 'cv_file', None))
    if not has_file:
        return {
            'available': False,
            'filename': None,
            'view_url': None,
            'download_url': None,
        }

    base = reverse('profile-cv-file', kwargs={'pk': profile.pk})
    view_url = request.build_absolute_uri(base) if request else base
    download_url = f'{view_url}?download=1' if view_url else None
    return {
        'available': True,
        'filename': profile.cv_file.name.rsplit('/', 1)[-1],
        'view_url': view_url,
        'download_url': download_url,
    }
