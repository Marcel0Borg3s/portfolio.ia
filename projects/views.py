import mimetypes

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from projects.models import Project
from projects.serializers import ProjectSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer


class ProjectImageThrottle(AnonRateThrottle):
    scope = 'knowledge-read'


class ProjectImageView(APIView):
    """Serve a captura de tela do projeto.

    A imagem não é servida por /media/ em produção (o Django só publica media com
    DEBUG ligado), então ela tem endpoint próprio, com cache público de um dia.
    """

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ProjectImageThrottle]

    @extend_schema(
        tags=['projetos'],
        responses={200: OpenApiTypes.BINARY, 404: OpenApiTypes.OBJECT},
        description='Captura de tela do projeto, para o card do portfólio.',
    )
    def get(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        if not project.image:
            raise Http404('Este projeto não tem imagem cadastrada.')

        filename = project.image.name.rsplit('/', 1)[-1]
        content_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
        response = FileResponse(
            project.image.open('rb'),
            as_attachment=False,
            filename=filename,
            content_type=content_type,
        )
        response['Cache-Control'] = 'public, max-age=86400'
        return response
