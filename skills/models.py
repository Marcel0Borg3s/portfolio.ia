import uuid

from django.db import models


class Skill(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, verbose_name='Competência: ')
    category = models.CharField(
        max_length=80,
        verbose_name='Categoria (backend, frontend, dados): ',
        blank=True,
    )
    level = models.CharField(
        max_length=50,
        verbose_name='Nível (básico, intermediário, avançado): ',
        blank=True,
    )
    description = models.TextField(verbose_name='Descrição (opcional): ', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Competência Técnica'
        verbose_name_plural = 'Competências Técnicas'
        ordering = ['name']

    def __str__(self):
        return self.name
