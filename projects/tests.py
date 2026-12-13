"""Endpoint da captura de tela do projeto.

/media/ não é público em produção, então o card usa este endpoint, com cache de um dia.
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from projects.models import Project
from projects.serializers import ProjectSerializer


class ProjectImageEndpointTests(TestCase):
    def test_serve_a_imagem_com_cache(self):
        project = Project.objects.create(
            title='Havya Control',
            description='Case',
            image=SimpleUploadedFile('painel.png', b'\x89PNG\r\n\x1a\nfake'),
        )
        response = self.client.get(reverse('project-image', kwargs={'pk': project.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertIn('max-age=86400', response['Cache-Control'])

    def test_projeto_sem_imagem_responde_404(self):
        project = Project.objects.create(title='Sem imagem', description='Case')
        response = self.client.get(reverse('project-image', kwargs={'pk': project.pk}))
        self.assertEqual(response.status_code, 404)

    def test_serializer_aponta_para_o_endpoint_e_esconde_o_upload(self):
        project = Project.objects.create(
            title='Com imagem',
            description='Case',
            image=SimpleUploadedFile('painel.png', b'\x89PNG\r\n\x1a\nfake'),
            image_alt='Painel',
        )
        data = ProjectSerializer(project).data
        self.assertTrue(data['image_url'].endswith(f'/projects/{project.pk}/image/'))
        self.assertEqual(data['image_alt'], 'Painel')
        self.assertNotIn('image', data)
