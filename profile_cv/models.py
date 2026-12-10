from django.db import models
import uuid

from profile_cv.validators import validate_cv_content


class Profile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    personal_data = models.TextField(verbose_name='Dados Pessoais: ')
    personal_show = models.TextField(verbose_name='Apresentação Pessoal (opcional): ', null=True, blank=True)
    cv_file = models.FileField(
        upload_to='cv/',
        verbose_name='Currículo em PDF ou DOCX: ',
        null=True,
        blank=True,
        validators=[validate_cv_content],
        help_text='Arquivo que o recrutador pode visualizar, baixar e que alimenta o assistente de IA.',
    )
    cv_updated_at = models.DateTimeField(verbose_name='Currículo Atualizado em: ', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Perfil'
        verbose_name_plural = 'Perfis'

    def __str__(self):
            return self.personal_data

