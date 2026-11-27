import uuid

from django.db import models


class Education(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.CharField(max_length=150, verbose_name='Instituição de Ensino: ')
    course = models.CharField(max_length=150, verbose_name='Curso: ')
    level = models.CharField(
        max_length=50,
        verbose_name='Nível (técnico, graduação, pós-graduação): ',
    )
    start_year = models.PositiveSmallIntegerField(verbose_name='Ano de Início: ')
    end_year = models.PositiveSmallIntegerField(
        verbose_name='Ano de Conclusão (opcional): ',
        null=True,
        blank=True,
    )
    description = models.TextField(verbose_name='Descrição (opcional): ', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Formação Acadêmica'
        verbose_name_plural = 'Formações Acadêmicas'
        ordering = ['-start_year']

    def __str__(self):
        return f'{self.course} - {self.institution}'
