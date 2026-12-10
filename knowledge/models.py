import uuid

from django.db import models


class KnowledgeSource(models.Model):
    """Uma seção de conhecimento: o currículo em arquivo ou um bloco do banco.

    Cada seção é reconstruída no reindex e aparece para o recrutador como
    "fonte" das respostas do assistente.
    """

    KIND_CV = 'cv'
    KIND_PROFILE = 'profile'
    KIND_EXPERIENCE = 'experience'
    KIND_EDUCATION = 'education'
    KIND_SKILL = 'skill'
    KIND_PROJECT = 'project'
    KIND_CERTIFICATION = 'certification'

    KINDS = [
        (KIND_CV, 'Currículo (arquivo)'),
        (KIND_PROFILE, 'Perfil profissional'),
        (KIND_EXPERIENCE, 'Experiências profissionais'),
        (KIND_EDUCATION, 'Formação acadêmica'),
        (KIND_SKILL, 'Competências técnicas'),
        (KIND_PROJECT, 'Projetos'),
        (KIND_CERTIFICATION, 'Certificações'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=20, verbose_name='Tipo: ', choices=KINDS)
    ref = models.CharField(
        max_length=120,
        verbose_name='Referência: ',
        help_text='Identificador estável da seção.',
    )
    title = models.CharField(max_length=200, verbose_name='Título: ')
    content_hash = models.CharField(max_length=64, verbose_name='Hash do Conteúdo: ')
    chunk_count = models.PositiveIntegerField(verbose_name='Trechos: ', default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Fonte de Conhecimento'
        verbose_name_plural = 'Fontes de Conhecimento'
        ordering = ['kind', 'title']
        constraints = [
            models.UniqueConstraint(fields=['kind', 'ref'], name='unique_knowledge_source'),
        ]

    def __str__(self):
        return self.title


class Chunk(models.Model):
    """Trecho de uma fonte, com o vetor de embedding já normalizado.

    O índice vive no banco porque um currículo tem poucas centenas de trechos:
    a similaridade em memória resolve sem um serviço vetorial externo.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(
        KnowledgeSource,
        verbose_name='Fonte: ',
        related_name='chunks',
        on_delete=models.CASCADE,
    )
    position = models.PositiveIntegerField(verbose_name='Posição: ', default=0)
    page = models.PositiveIntegerField(
        verbose_name='Página (opcional): ',
        null=True,
        blank=True,
    )
    content = models.TextField(verbose_name='Conteúdo: ')
    embedding = models.JSONField(verbose_name='Embedding: ', default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Trecho Indexado'
        verbose_name_plural = 'Trechos Indexados'
        ordering = ['source', 'position']
        indexes = [models.Index(fields=['source', 'position'], name='chunk_source_position')]

    def __str__(self):
        return f'{self.source.title} #{self.position}'


class IndexRun(models.Model):
    """Execução do reindex, para o frontend mostrar o estado do conhecimento."""

    STATUS_PENDING = 'pending'
    STATUS_RUNNING = 'running'
    STATUS_OK = 'ok'
    STATUS_ERROR = 'error'

    STATUSES = [
        (STATUS_PENDING, 'Pendente'),
        (STATUS_RUNNING, 'Em execução'),
        (STATUS_OK, 'Concluído'),
        (STATUS_ERROR, 'Erro'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    status = models.CharField(
        max_length=20,
        verbose_name='Estado: ',
        choices=STATUSES,
        default=STATUS_PENDING,
    )
    embedding_model = models.CharField(
        max_length=100,
        verbose_name='Modelo de Embedding: ',
        blank=True,
    )
    signature = models.CharField(max_length=64, verbose_name='Assinatura do Índice: ', blank=True)
    sources = models.PositiveIntegerField(verbose_name='Fontes: ', default=0)
    chunks = models.PositiveIntegerField(verbose_name='Trechos: ', default=0)
    params = models.JSONField(verbose_name='Parâmetros: ', default=dict, blank=True)
    warning = models.TextField(verbose_name='Avisos: ', blank=True)
    error = models.TextField(verbose_name='Erro: ', blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(verbose_name='Finalizado em: ', null=True, blank=True)

    class Meta:
        verbose_name = 'Execução do Índice'
        verbose_name_plural = 'Execuções do Índice'
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.get_status_display()} - {self.started_at:%d/%m/%Y %H:%M}'
