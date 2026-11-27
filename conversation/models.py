import uuid

from django.db import models


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session_id = models.UUIDField(
        verbose_name='Sessão: ',
        default=uuid.uuid4,
        db_index=True,
        editable=False,
    )
    question = models.TextField(verbose_name='Pergunta: ')
    answer = models.TextField(verbose_name='Resposta: ', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Conversa'
        verbose_name_plural = 'Conversas'
        ordering = ['-created_at']

    def __str__(self):
        return self.question[:60]
