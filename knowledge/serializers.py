from rest_framework import serializers


class ChatRequestSerializer(serializers.Serializer):
    """Pergunta do recrutador, opcionalmente dentro de uma sessão existente."""

    question = serializers.CharField(
        max_length=1000,
        trim_whitespace=True,
        error_messages={'blank': 'Escreva a pergunta.'},
    )
    session_id = serializers.UUIDField(required=False, allow_null=True)

    def validate_question(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Escreva a pergunta.')
        return value


class ReindexRequestSerializer(serializers.Serializer):
    """Reindexação manual, para quando o candidato atualiza o currículo."""

    force = serializers.BooleanField(
        required=False,
        default=False,
        help_text='Refaz o índice mesmo que o conteúdo não tenha mudado.',
    )
