"""Endpoints de infraestrutura do projeto."""

from __future__ import annotations

from django.http import JsonResponse


def health(request) -> JsonResponse:
    """Ping sem banco e sem IA, para o frontend saber se a API está no ar."""
    return JsonResponse({'status': 'ok', 'service': 'portfolio.ia', 'version': '1.0.0'})
