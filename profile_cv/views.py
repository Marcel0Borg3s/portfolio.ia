import mimetypes

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from profile_cv.models import Profile
from profile_cv.serializers import ProfileSerializer


class CVDownloadThrottle(AnonRateThrottle):
    """Download é público; o limite evita uso do arquivo como CDN de terceiros."""

    scope = 'knowledge-read'


class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer

    def perform_create(self, serializer):
        profile = serializer.save()
        if profile.cv_file:
            profile.cv_updated_at = timezone.now()
            profile.save(update_fields=['cv_updated_at'])

    def perform_update(self, serializer):
        profile = serializer.save()
        if 'cv_file' in self.request.FILES:
            profile.cv_updated_at = timezone.now()
            profile.save(update_fields=['cv_updated_at'])


class ProfileCVPDFView(APIView):
    """Entrega a versão em PDF do currículo.

    É a leitura principal do recrutador: abre no navegador e no celular sem baixar nada.
    Com ?download=1, vem como anexo.
    """

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [CVDownloadThrottle]

    @extend_schema(
        tags=['curriculo'],
        parameters=[
            OpenApiParameter(
                name='download',
                type=bool,
                location=OpenApiParameter.QUERY,
                description='1 ou true força o download como anexo.',
            )
        ],
        responses={200: OpenApiTypes.BINARY, 404: OpenApiTypes.OBJECT},
        description='Versão em PDF do currículo: inline para leitura, anexo com ?download=1.',
    )
    def get(self, request, pk):
        profile = get_object_or_404(Profile, pk=pk)
        if not profile.cv_pdf:
            raise Http404('Este perfil ainda não tem a versão em PDF do currículo.')

        as_attachment = request.query_params.get('download') in {'1', 'true', 'sim'}
        filename = profile.cv_pdf.name.rsplit('/', 1)[-1]

        return FileResponse(
            profile.cv_pdf.open('rb'),
            as_attachment=as_attachment,
            filename=filename,
            content_type='application/pdf',
        )


class ProfileCVFileView(APIView):
    """Entrega o currículo para o recrutador.

    Sem query string, o arquivo abre no navegador (inline); com ?download=1,
    vem como anexo. É o mesmo arquivo que alimenta o assistente de IA.
    """

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [CVDownloadThrottle]

    @extend_schema(
        tags=['curriculo'],
        parameters=[
            OpenApiParameter(
                name='download',
                type=bool,
                location=OpenApiParameter.QUERY,
                description='1 ou true força o download como anexo.',
            )
        ],
        responses={200: OpenApiTypes.BINARY, 404: OpenApiTypes.OBJECT},
        description=(
            'Entrega o currículo anexado ao perfil: inline para leitura no navegador '
            '(PDF) e como anexo com ?download=1.'
        ),
    )
    def get(self, request, pk):
        profile = get_object_or_404(Profile, pk=pk)
        if not profile.cv_file:
            raise Http404('Este perfil ainda não tem currículo anexado.')

        as_attachment = request.query_params.get('download') in {'1', 'true', 'sim'}
        filename = profile.cv_file.name.rsplit('/', 1)[-1]
        content_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'

        return FileResponse(
            profile.cv_file.open('rb'),
            as_attachment=as_attachment,
            filename=filename,
            content_type=content_type,
        )
