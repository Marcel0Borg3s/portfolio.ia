"""API do conhecimento: estado do índice, chat com continuidade e visão geral.

Os endpoints foram desenhados para o frontend do recrutador:
    GET  /api/v1/portfolio/                -> tudo o que a página mostra, numa chamada
    GET  /api/v1/knowledge/status/         -> o índice está pronto? o que entrou?
    POST /api/v1/knowledge/chat/           -> pergunta + sessão -> resposta com fontes
    GET  /api/v1/knowledge/chat/<id>/      -> histórico da sessão
    DELETE /api/v1/knowledge/chat/<id>/    -> encerra a sessão
    POST /api/v1/knowledge/reindex/        -> reconstrói o índice do currículo
"""

from __future__ import annotations

import hmac
import logging
import re

from django.conf import settings
from django.urls import reverse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from certifications.models import Certification
from certifications.serializers import CertificationSerializer
from conversation.models import Conversation
from education.models import Education
from education.serializers import EducationSerializer
from experience.models import Experience
from experience.serializers import ExperienceSerializer
from knowledge.serializers import ChatRequestSerializer, ReindexRequestSerializer
from knowledge.services import ai, index, rag
from knowledge.services.links import cv_links
from profile_cv.models import Profile
from profile_cv.serializers import ProfileSerializer
from projects.models import Project
from projects.serializers import ProjectSerializer
from skills.models import Skill
from skills.serializers import SkillSerializer

logger = logging.getLogger(__name__)


class ChatRateThrottle(AnonRateThrottle):
    """Protege a chave de API: o chat é público, mas limitado por IP."""

    scope = 'knowledge-chat'


class ChatDayThrottle(AnonRateThrottle):
    """Teto diário por IP: o limite por minuto não impede uso abusivo por horas."""

    scope = 'knowledge-chat-day'


class ReindexRateThrottle(AnonRateThrottle):
    scope = 'knowledge-reindex'


class ReadRateThrottle(AnonRateThrottle):
    scope = 'knowledge-read'


def _current_profile() -> Profile | None:
    return Profile.objects.order_by('created_at').first()


def _reindex_allowed(request) -> bool:
    """Reindexar custa chamadas de embeddings, então por padrão fica fechado.

    Com KNOWLEDGE_REINDEX_TOKEN definido, exige o header X-Reindex-Token
    (comparação em tempo constante). Sem token, só libera em desenvolvimento:
    em produção (DEBUG=0) a rota fica fechada em vez de virar torneira de custo.
    """
    expected = getattr(settings, 'KNOWLEDGE_REINDEX_TOKEN', '')
    if not expected:
        return settings.DEBUG
    provided = request.headers.get('X-Reindex-Token', '')
    return hmac.compare_digest(provided, expected)


_SECRET_IN_MESSAGE = re.compile(r'(sk-|gho_|ghp_|Bearer\s+)[A-Za-z0-9_\-]{8,}', re.IGNORECASE)


def _safe_error(exc: Exception) -> str:
    """Mensagem de erro sem segredo e sem stack: provedor às vezes ecoa a chave."""
    message = f'{type(exc).__name__}: {exc}'
    return _SECRET_IN_MESSAGE.sub(r'\1***', message)[:300]


def _ai_error_detail(exc: Exception) -> str:
    """Detalhe para o cliente: técnico em desenvolvimento, genérico em produção."""
    return _safe_error(exc) if settings.DEBUG else 'O assistente está indisponível agora.'


class KnowledgeStatusView(APIView):
    """Painel do conhecimento: pronto para responder? quais seções entraram?"""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ReadRateThrottle]

    @extend_schema(
        tags=['knowledge'],
        responses={200: OpenApiTypes.OBJECT},
        description='Estado do índice, seções indexadas, estado da IA e links do currículo.',
    )
    def get(self, request):
        profile = _current_profile()
        payload = index.index_status()
        payload['cv'] = cv_links(request, profile)
        return Response(payload)


class ReindexAPIView(APIView):
    """Reconstrói o índice a partir do banco e do currículo anexado."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ReindexRateThrottle]

    @extend_schema(
        tags=['knowledge'],
        request=ReindexRequestSerializer,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 503: OpenApiTypes.OBJECT},
        description=(
            'Reconstrói o índice. Sem force, reaproveita o resultado anterior quando o '
            'conteúdo não mudou. Com KNOWLEDGE_REINDEX_TOKEN definido, exige o header '
            'X-Reindex-Token.'
        ),
    )
    def post(self, request):
        if not _reindex_allowed(request):
            return Response(
                {'detail': 'Token de reindexação inválido.', 'code': 'forbidden'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ReindexRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            run = index.reindex(force=serializer.validated_data['force'])
        except index.KnowledgeIndexError as exc:
            return Response(
                {'detail': str(exc), 'code': 'nothing_to_index'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ai.AIError as exc:
            logger.warning('Reindexação falhou: %s', _safe_error(exc))
            return Response(
                {'detail': _ai_error_detail(exc), 'code': 'ai_error'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        payload = index.index_status()
        payload['cv'] = cv_links(request, _current_profile())
        payload['run_id'] = str(run.pk)
        return Response(payload, status=status.HTTP_200_OK)


class ChatAPIView(APIView):
    """Pergunta do recrutador. Sem session_id, uma sessão nova é criada."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ChatRateThrottle, ChatDayThrottle]

    @extend_schema(
        tags=['chat'],
        request=ChatRequestSerializer,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT, 503: OpenApiTypes.OBJECT},
        description=(
            'Responde a pergunta com base no currículo e devolve as fontes. Sem session_id, '
            'cria uma sessão nova; com session_id, continua a conversa.'
        ),
    )
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            result = rag.answer_question(data['question'], data.get('session_id'))
        except rag.EmptyIndexError as exc:
            return Response(
                {'detail': str(exc), 'code': 'empty_index'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except ai.AIError as exc:
            logger.warning('Falha ao responder: %s', _safe_error(exc))
            return Response(
                {'detail': _ai_error_detail(exc), 'code': 'ai_error'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except ValueError as exc:
            return Response(
                {'detail': str(exc), 'code': 'invalid_question'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payload = result.as_dict()
        payload['history_url'] = request.build_absolute_uri(
            reverse('knowledge-session', kwargs={'session_id': result.session_id})
        )
        return Response(payload, status=status.HTTP_200_OK)


class ChatSessionAPIView(APIView):
    """Histórico da conversa: permite reabrir a sessão no navegador."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ReadRateThrottle]

    @extend_schema(
        tags=['chat'],
        responses={200: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
        description='Histórico da sessão, com pergunta, resposta e fontes de cada turno.',
    )
    def get(self, request, session_id):
        if not Conversation.objects.filter(session_id=session_id).exists():
            return Response(
                {'detail': 'Sessão não encontrada.', 'code': 'session_not_found'},
                status=status.HTTP_404_NOT_FOUND,
            )
        payload = rag.session_history(session_id)
        payload['cv'] = cv_links(request, _current_profile())
        return Response(payload)

    @extend_schema(
        tags=['chat'],
        responses={204: None, 404: OpenApiTypes.OBJECT},
        description='Encerra a sessão e apaga o histórico dela.',
    )
    def delete(self, request, session_id):
        deleted = rag.clear_session(session_id)
        if deleted == 0:
            return Response(
                {'detail': 'Sessão não encontrada.', 'code': 'session_not_found'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class PortfolioOverviewAPIView(APIView):
    """Payload único que sustenta a página do recrutador.

    Perfil + seções estruturadas + currículo para visualizar/baixar + estado do
    assistente. O frontend só precisa renderizar cards e o chat.
    """

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ReadRateThrottle]

    @extend_schema(
        tags=['portfolio'],
        responses={200: OpenApiTypes.OBJECT},
        description=(
            'Payload único da página do recrutador: perfil, seções, currículo para '
            'visualizar e baixar, e estado do assistente.'
        ),
    )
    def get(self, request):
        context = {'request': request}
        profile = _current_profile()
        knowledge = index.index_status()

        sections = {
            'experience': ExperienceSerializer(
                Experience.objects.all(), many=True, context=context
            ).data,
            'education': EducationSerializer(
                Education.objects.all(), many=True, context=context
            ).data,
            'skills': SkillSerializer(Skill.objects.all(), many=True, context=context).data,
            'projects': ProjectSerializer(Project.objects.all(), many=True, context=context).data,
            'certifications': CertificationSerializer(
                Certification.objects.all(), many=True, context=context
            ).data,
        }

        return Response(
            {
                'candidate': {
                    'profile': ProfileSerializer(profile, context=context).data
                    if profile
                    else None,
                    'cv': cv_links(request, profile),
                },
                'sections': sections,
                'assistant': {
                    'ready': knowledge['indexed'] and knowledge['ai']['configured'],
                    'chat_endpoint': request.build_absolute_uri(reverse('knowledge-chat')),
                    'chat_method': 'POST',
                    'status_endpoint': request.build_absolute_uri(reverse('knowledge-status')),
                    **knowledge['ai'],
                },
                'knowledge': {
                    key: knowledge[key]
                    for key in (
                        'indexed',
                        'stale',
                        'sources',
                        'chunks',
                        'embedding_model',
                        'sections',
                        'last_run',
                        'warnings',
                    )
                },
            }
        )


class KnowledgeSourcesAPIView(APIView):
    """Lista as seções indexadas, com contagem de trechos por seção."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ReadRateThrottle]

    @extend_schema(
        tags=['knowledge'],
        responses={200: OpenApiTypes.OBJECT},
        description='Seções indexadas com a contagem de trechos de cada uma.',
    )
    def get(self, request):
        from knowledge.models import KnowledgeSource

        sources = KnowledgeSource.objects.all()
        return Response(
            {
                'count': sources.count(),
                'sources': [
                    {
                        'id': str(source.pk),
                        'kind': source.kind,
                        'kind_label': source.get_kind_display(),
                        'title': source.title,
                        'ref': source.ref,
                        'chunks': source.chunk_count,
                        'updated_at': source.updated_at.isoformat(),
                    }
                    for source in sources
                ],
            }
        )
