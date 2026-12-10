"""Comando de reindexação: python manage.py knowledge_reindex [--force] [--status]."""

from __future__ import annotations

import json

from django.core.management.base import BaseCommand, CommandError

from knowledge.services import ai, index


class Command(BaseCommand):
    help = 'Reconstrói o índice de conhecimento (currículo + seções do portfólio).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Refaz o índice mesmo que o conteúdo não tenha mudado.',
        )
        parser.add_argument(
            '--status',
            action='store_true',
            help='Somente mostra o estado atual do índice.',
        )

    def handle(self, *args, **options):
        if options['status']:
            self.stdout.write(json.dumps(index.index_status(), indent=2, ensure_ascii=False))
            return

        try:
            run = index.reindex(force=options['force'])
        except index.KnowledgeIndexError as exc:
            raise CommandError(str(exc)) from exc
        except ai.AIError as exc:
            raise CommandError(f'Falha de IA: {exc}') from exc

        self.stdout.write(
            self.style.SUCCESS(
                f'Índice pronto: {run.sources} seções, {run.chunks} trechos '
                f'({run.embedding_model}).'
            )
        )
        if run.warning:
            self.stdout.write(self.style.WARNING(f'Avisos:\n{run.warning}'))
