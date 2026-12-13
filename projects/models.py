import uuid

from django.db import models


class Project(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=150, verbose_name='Título do Projeto: ')
    description = models.TextField(verbose_name='Descrição: ')
    technologies = models.CharField(
        max_length=255,
        verbose_name='Tecnologias (separadas por vírgula): ',
        blank=True,
    )
    repository_url = models.URLField(verbose_name='Repositório (opcional): ', blank=True)
    deploy_url = models.URLField(verbose_name='Deploy (opcional): ', blank=True)
    secondary_url = models.URLField(
        verbose_name='Link secundário (opcional): ',
        blank=True,
        help_text='Segundo endereço do projeto, como o repositório do frontend.',
    )
    secondary_label = models.CharField(
        max_length=40,
        verbose_name='Rótulo do link secundário: ',
        blank=True,
    )
    is_featured = models.BooleanField(verbose_name='Destaque: ', default=False)
    image = models.ImageField(
        upload_to='projects/',
        verbose_name='Imagem (opcional): ',
        blank=True,
        null=True,
        help_text='Captura de tela do sistema, sem dado real de cliente.',
    )
    image_alt = models.CharField(
        max_length=160,
        verbose_name='Texto alternativo da imagem (opcional): ',
        blank=True,
        help_text='Descreve a imagem para leitores de tela.',
    )
    priority = models.PositiveSmallIntegerField(
        verbose_name='Prioridade (maior aparece primeiro): ',
        default=0,
        help_text='Ordena os projetos pelo interesse, depois do destaque.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Projeto'
        verbose_name_plural = 'Projetos'
        ordering = ['-is_featured', '-priority', '-created_at']

    def __str__(self):
        return self.title
