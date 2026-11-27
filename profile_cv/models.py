from django.db import models
import uuid


class Profile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    personal_data = models.TextField(verbose_name='Dados Pessoais: ')
    personal_show = models.TextField(verbose_name='Apresentação Pessoal (opcional): ', null=True, blank=True)   
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
            return self.personal_data
