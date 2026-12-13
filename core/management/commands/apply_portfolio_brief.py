"""Aplica o alinhamento de conteúdo do brief de recolocacao de dez/2026.

Muda só dado: prioridades, texto do case do Havya Control, narrativa do topo,
cursos destacados e o status da pós-graduação. Depois de rodar, execute
``manage.py knowledge_reindex`` para o assistente citar o texto novo.

    python manage.py apply_portfolio_brief --dry-run
    python manage.py apply_portfolio_brief
"""

import re
import unicodedata

from django.core.management.base import BaseCommand
from django.db import transaction

from certifications.models import Certification
from education.models import Education
from experience.models import Experience
from profile_cv.models import Profile
from projects.models import Project

# Ordem cronológica (mais recente primeiro). O front ordena por prioridade.
EXPERIENCE_PRIORITY = (
    ('LMP Certificações', 30),
    ('QM Estética Automotiva', 20),
    ('Autônomo', 10),
    ('GRSA', 5),
)

# Formações na ordem que interessa ao recrutador (pós em andamento primeiro).
EDUCATION_PRIORITY = (
    ('DevOps', 30),
    ('Análise e Desenvolvimento de Sistemas', 20),
    ('Gestão de Recursos Humanos', 10),
    ('Análise de Sistemas de Computação', 5),
)

ADS_COURSE = 'Análise e Desenvolvimento de Sistemas'
ADS_END_YEAR = 2025

# Os oito cursos que aparecem antes do "ver as outras".
CERTIFICATION_PRIORITY = (
    ('Imersão Agentes Autônomos', 30),
    ('Imersão IA para Devs', 25),
    ('Imersão IA Builders', 22),
    ('Django Master: arquitetura', 20),
    ('Django Master: APIs', 18),
    ('Django Master: aplicações', 16),
    ('Curso de Formação Continuada em Python', 14),
    ('LMP: Processos de Certificação', 12),
)

NARRATIVE = (
    'Treze anos em processos auditados e conformidade, hoje unindo rotina de '
    'controle a automação com Python, Django e IA. Busco posição de Analista de '
    'Processos e Riscos em Campinas e estou disponível para novas oportunidades. '
    'A Havya, citada nos projetos, é meu projeto pessoal de automação, não uma empresa.'
)

HAVYA_CONTROL_DESCRIPTION = (
    'Sistema interno criado para uma empresa de formações: recebe as listas de '
    'presença via Google Forms, confere a frequência dos participantes, gera '
    'relatórios de controle e emite e envia os certificados por e-mail no padrão '
    'da empresa. Python, Django e PostgreSQL, hospedado em VPS própria. Resultado: '
    'a conferência que levava cerca de 5 horas passou a levar cerca de 40 minutos.'
)

DEVOPS_NOTE = ' Em andamento, com conclusão prevista para 2027.'
DEVOPS_END_YEAR = 2027

CREDENTIAL_CODE = re.compile(r'\s*C[oó]digo da credencial:[^.]*\.', re.IGNORECASE)


def _fold(text: str) -> str:
    """Compara sem acento nem caixa, para o casamento não depender do banco."""
    stripped = unicodedata.normalize('NFKD', text)
    return ''.join(char for char in stripped if not unicodedata.combining(char)).lower()


class Command(BaseCommand):
    help = 'Aplica o conteúdo do brief de recolocação no banco local.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Mostra sem gravar.')

    def handle(self, *args, **options):
        dry = options['dry_run']
        with transaction.atomic():
            changes = []
            changes += self._experience_priority(dry)
            changes += self._certification_codes(dry)
            changes += self._certification_priority(dry)
            changes += self._havya_control(dry)
            changes += self._narrative(dry)
            changes += self._devops_status(dry)
            changes += self._ads_to_education(dry)
            changes += self._education_priority(dry)
            if dry:
                transaction.set_rollback(True)
        for line in changes or ['nada a mudar, o banco já está alinhado']:
            self.stdout.write(line)
        if changes:
            self.stdout.write(
                self.style.SUCCESS(
                    f'{len(changes)} ajuste(s) {"simulado(s)" if dry else "aplicado(s)"}. '
                    'Rode knowledge_reindex para o assistente citar o texto novo.'
                )
            )

    def _ads_to_education(self, dry: bool) -> list[str]:
        """Move a pós de ADS da lista de cursos para a formação acadêmica."""
        out = []
        existing = Education.objects.filter(course__icontains=ADS_COURSE).first()
        if existing is None:
            out.append('formação: pós de ADS adicionada em Formação acadêmica')
            if not dry:
                Education.objects.create(
                    institution='Faculdade Líbano',
                    course=ADS_COURSE,
                    level='Pós-graduação Lato Sensu',
                    start_year=None,
                    end_year=ADS_END_YEAR,
                    description='Pós-graduação lato sensu concluída em novembro de 2025.',
                    priority=20,
                )

        certification = Certification.objects.filter(name__istartswith=ADS_COURSE).first()
        if certification is not None:
            out.append(f'certificação {certification.name}: movida para formação, sai da lista de cursos')
            if not dry:
                Certification.objects.filter(pk=certification.pk).delete()
        return out

    def _education_priority(self, dry: bool) -> list[str]:
        out = []
        for prefix, priority in EDUCATION_PRIORITY:
            target = next(
                (item for item in Education.objects.all()
                 if _fold(item.course).startswith(_fold(prefix))),
                None,
            )
            if target is None:
                out.append(f'aviso: formação "{prefix}" não encontrada')
                continue
            if target.priority == priority:
                continue
            out.append(f'formação {target.course}: prioridade {target.priority} -> {priority}')
            if not dry:
                Education.objects.filter(pk=target.pk).update(priority=priority)
        return out

    def _experience_priority(self, dry: bool) -> list[str]:
        out = []
        for prefix, priority in EXPERIENCE_PRIORITY:
            target = next(
                (item for item in Experience.objects.all()
                 if _fold(item.profissional_exp).startswith(_fold(prefix))),
                None,
            )
            if target is None:
                out.append(f'aviso: experiência "{prefix}" não encontrada')
                continue
            if target.priority == priority:
                continue
            out.append(f'experiência {prefix}: prioridade {target.priority} -> {priority}')
            if not dry:
                Experience.objects.filter(pk=target.pk).update(priority=priority)
        return out

    def _certification_codes(self, dry: bool) -> list[str]:
        out = []
        for item in Certification.objects.all():
            cleaned = CREDENTIAL_CODE.sub('', item.description or '').strip()
            if cleaned == (item.description or '').strip():
                continue
            out.append(f'certificação {item.name}: código de credencial removido da exibição')
            if not dry:
                Certification.objects.filter(pk=item.pk).update(description=cleaned)
        return out

    def _certification_priority(self, dry: bool) -> list[str]:
        out = []
        for prefix, priority in CERTIFICATION_PRIORITY:
            target = next(
                (item for item in Certification.objects.all()
                 if _fold(item.name).startswith(_fold(prefix))),
                None,
            )
            if target is None:
                out.append(f'aviso: certificação "{prefix}" não encontrada')
                continue
            if target.priority == priority:
                continue
            out.append(f'certificação {target.name}: prioridade {target.priority} -> {priority}')
            if not dry:
                Certification.objects.filter(pk=target.pk).update(priority=priority)
        return out

    def _havya_control(self, dry: bool) -> list[str]:
        target = Project.objects.filter(title__startswith='Havya Control').first()
        if target is None:
            return ['aviso: projeto Havya Control não encontrado']
        if target.description == HAVYA_CONTROL_DESCRIPTION:
            return []
        if not dry:
            Project.objects.filter(pk=target.pk).update(
                description=HAVYA_CONTROL_DESCRIPTION,
                image_alt=(
                    'Painel de visão geral do Havya Control com indicadores de '
                    'programas, participantes, presença e certificados emitidos.'
                ),
            )
        return ['projeto Havya Control: descrição do case atualizada']

    def _narrative(self, dry: bool) -> list[str]:
        profile = Profile.objects.first()
        if profile is None:
            return ['aviso: perfil não encontrado']
        current = profile.personal_show or ''
        if NARRATIVE in current:
            return []
        if not dry:
            Profile.objects.filter(pk=profile.pk).update(
                personal_show=f'{NARRATIVE}\n\n{current}'.strip()
            )
        return ['perfil: parágrafo de narrativa e transição no topo']

    def _devops_status(self, dry: bool) -> list[str]:
        target = Education.objects.filter(course__icontains='DevOps').first()
        if target is None:
            return ['aviso: formação de DevOps não encontrada']
        out = []
        if target.end_year != DEVOPS_END_YEAR:
            out.append(f'formação DevOps: fim {target.end_year} -> {DEVOPS_END_YEAR} (cursando)')
            if not dry:
                Education.objects.filter(pk=target.pk).update(end_year=DEVOPS_END_YEAR)
        if DEVOPS_NOTE.strip() not in (target.description or ''):
            out.append('formação DevOps: nota de cursando na descrição')
            if not dry:
                description = ((target.description or '').rstrip() + DEVOPS_NOTE).strip()
                Education.objects.filter(pk=target.pk).update(description=description)
        return out
