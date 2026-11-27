from rest_framework import viewsets
from aiconfiguration.models import AIConfiguration
from aiconfiguration.serializers import AIConfigurationSerializer


class AIConfigurationViewSet(viewsets.ModelViewSet):
    queryset = AIConfiguration.objects.all()
    serializer_class = AIConfigurationSerializer
