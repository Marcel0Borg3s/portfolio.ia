import uuid

from django.db import models


class Certification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150, verbose_name='Certificação: ')
    issuer = models.CharField(max_length=150, verbose_name='Instituição Emissora: ')
    issue_date = models.DateField(verbose_name='Data de Emissão (opcional): ', null=True, blank=True)
    credential_url = models.URLField(verbose_name='URL da Credencial (opcional): ', blank=True)
    description = models.TextField(verbose_name='Descrição (opcional): ', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Certificação'
        verbose_name_plural = 'Certificações'
        ordering = ['-issue_date', 'name']

    def __str__(self):
        return f'{self.name} - {self.issuer}'
