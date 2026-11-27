from rest_framework import viewsets
from conversation.models import Conversation
from conversation.serializers import ConversationSerializer


class ConversationViewSet(viewsets.ModelViewSet):
    queryset = Conversation.objects.all()
    serializer_class = ConversationSerializer
