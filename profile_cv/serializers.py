from pathlib import Path

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from profile_cv.models import Profile
from profile_cv.validators import validate_cv_content
from knowledge.services import config
from knowledge.services.links import cv_links


class ProfileSerializer(serializers.ModelSerializer):
    cv = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = '__all__'
        read_only_fields = ('cv_updated_at',)
        extra_kwargs = {'cv_file': {'write_only': True}, 'cv_pdf': {'write_only': True}}

    def get_cv(self, obj) -> dict:
        """URLs prontas para o card do currículo (visualizar e baixar)."""
        return cv_links(self.context.get('request'), obj)

    def validate_cv_file(self, value):
        """Aceita só formatos que o extrator consegue ler, com tamanho e conteúdo coerentes."""
        if not value:
            return value
        suffix = Path(value.name).suffix.lower()
        if suffix not in config.CV_SUFFIXES:
            raise serializers.ValidationError(
                f'Formato não suportado: {suffix or "sem extensão"}. '
                f'Use {", ".join(config.CV_SUFFIXES)}.'
            )
        if value.size > config.CV_MAX_BYTES:
            limit_mb = config.CV_MAX_BYTES // (1024 * 1024)
            raise serializers.ValidationError(f'O currículo deve ter no máximo {limit_mb} MB.')
        try:
            validate_cv_content(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages) from error
        return value

