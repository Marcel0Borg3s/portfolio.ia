from rest_framework import serializers
from aiconfiguration.models import AIConfiguration


class AIConfigurationSerializer(serializers.ModelSerializer):

    class Meta:
        model = AIConfiguration
        fields = '__all__'
