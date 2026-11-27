import uuid

from django.db import models


class AIConfiguration(models.Model):

    PROVIDERS = [
        ('openai', 'OpenAI'),
        ('deepseek', 'DeepSeek'),
        ('other', 'Outro'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, verbose_name='Nome da Configuração: ')
    provider = models.CharField(
        max_length=20,
        verbose_name='Provedor: ',
        choices=PROVIDERS,
        default='deepseek',
    )
    model_name = models.CharField(max_length=100, verbose_name='Modelo: ')
    system_prompt = models.TextField(verbose_name='Prompt do Sistema: ')
    instructions = models.TextField(verbose_name='Instruções Adicionais (opcional): ', blank=True)
    temperature = models.FloatField(verbose_name='Temperatura: ', default=0.7)
    max_tokens = models.PositiveIntegerField(verbose_name='Máximo de Tokens: ', default=1000)
    is_active = models.BooleanField(verbose_name='Ativa: ', default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuração da IA'
        verbose_name_plural = 'Configurações da IA'
        ordering = ['-is_active', 'name']

    def __str__(self):
        return self.name
