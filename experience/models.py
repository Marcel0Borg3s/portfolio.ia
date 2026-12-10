from django.db import models
import uuid


class Experience(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profissional_exp = models.TextField(verbose_name='Experiências Profissionais: ')
    priority = models.PositiveSmallIntegerField(
        verbose_name='Prioridade (maior aparece primeiro): ',
        default=0,
        help_text='Use para colocar as experiências mais interessantes na frente.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Experiência Profissional'
        verbose_name_plural = 'Experiências Profissionais'
        ordering = ['-priority', 'created_at']

    def __str__(self):
        return self.profissional_exp
