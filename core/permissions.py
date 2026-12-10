"""Permissões da API do portfólio."""

from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffOrReadOnly(BasePermission):
    """Leitura livre para o recrutador; escrita só para o dono (staff).

    O portfólio é público por definição: GET, HEAD e OPTIONS ficam abertos.
    Editar perfil, seções ou configuração de IA exige login staff no admin,
    porque o site não tem cadastro de usuário.
    """

    message = 'Somente o responsável pelo portfólio pode alterar estes dados.'

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)
