from rest_framework import viewsets
from rest_framework.permissions import IsAdminUser

from aiconfiguration.models import AIConfiguration
from aiconfiguration.serializers import AIConfigurationSerializer


class AIConfigurationViewSet(viewsets.ModelViewSet):
    """Configuração da IA: só o staff lê e edita (expõe prompt e instruções)."""

    queryset = AIConfiguration.objects.all()
    serializer_class = AIConfigurationSerializer
    permission_classes = [IsAdminUser]
