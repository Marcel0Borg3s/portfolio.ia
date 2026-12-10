from rest_framework import viewsets
from rest_framework.permissions import IsAdminUser

from conversation.models import Conversation
from conversation.serializers import ConversationSerializer


class ConversationViewSet(viewsets.ModelViewSet):
    """Histórico bruto de conversas: contém perguntas de recrutadores, só staff.

    O recrutador acessa a própria sessão pelo endpoint do knowledge, com o
    session_id que só ele conhece.
    """

    queryset = Conversation.objects.all()
    serializer_class = ConversationSerializer
    permission_classes = [IsAdminUser]
