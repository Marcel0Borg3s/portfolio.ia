from django.urls import reverse
from rest_framework import serializers
from projects.models import Project


class ProjectSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = '__all__'
        extra_kwargs = {'image': {'write_only': True}}

    def get_image_url(self, obj) -> str | None:
        """URL do endpoint da imagem, porque /media/ não é público em produção."""
        if not obj.image:
            return None
        base = reverse('project-image', kwargs={'pk': obj.pk})
        request = self.context.get('request')
        return request.build_absolute_uri(base) if request else base
