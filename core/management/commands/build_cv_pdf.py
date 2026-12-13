"""Gera a versão em PDF do currículo a partir do arquivo principal.

O recrutador lê no navegador e no celular; o DOCX continua disponível para quem quer
editar. O PDF é derivado, nunca editado à mão: rode este comando de novo depois de
trocar o currículo principal.

    python manage.py build_cv_pdf
    python manage.py build_cv_pdf --force
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

from django.core.files import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from profile_cv.models import Profile


class Command(BaseCommand):
    help = 'Converte o currículo principal em PDF e grava em Profile.cv_pdf.'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Gera mesmo se o PDF for mais novo.')
        parser.add_argument(
            '--soffice',
            default='soffice',
            help='Caminho do executável do LibreOffice (padrão: soffice).',
        )

    def handle(self, *args, **options):
        profile = Profile.objects.exclude(cv_file='').first()
        if profile is None:
            raise CommandError('Nenhum perfil com currículo anexado.')

        source = Path(profile.cv_file.path)
        if not source.exists():
            raise CommandError(f'Arquivo do currículo não encontrado: {source}')

        target_name = f'cv/{source.stem}.pdf'
        pdf_exists = bool(profile.cv_pdf)
        newer = pdf_exists and profile.cv_pdf.path and (
            Path(profile.cv_pdf.path).exists()
            and Path(profile.cv_pdf.path).stat().st_mtime >= source.stat().st_mtime
        )
        if newer and not options['force']:
            self.stdout.write(f'PDF já está mais novo que {source.name}, nada a fazer (use --force).')
            return

        if source.suffix.lower() == '.pdf':
            generated = source
        else:
            generated = self._convert(source, options['soffice'])

        if default_storage.exists(target_name):
            default_storage.delete(target_name)
        with generated.open('rb') as handle:
            saved = default_storage.save(target_name, File(handle))

        profile.cv_pdf.name = saved
        profile.save(update_fields=['cv_pdf'])
        size_kb = Path(profile.cv_pdf.path).stat().st_size // 1024
        self.stdout.write(
            self.style.SUCCESS(f'PDF gerado: {saved} ({size_kb} KB) a partir de {source.name}.')
        )

    def _convert(self, source: Path, soffice: str) -> Path:
        binary = shutil.which(soffice)
        if not binary:
            raise CommandError(
                'LibreOffice não encontrado. Instale o pacote libreoffice ou passe --soffice caminho.'
            )
        workdir = Path(tempfile.mkdtemp(prefix='cv-pdf-'))
        try:
            done = subprocess.run(
                [
                    binary,
                    '--headless',
                    '--norestore',
                    '--convert-to',
                    'pdf',
                    '--outdir',
                    str(workdir),
                    str(source),
                ],
                capture_output=True,
                timeout=180,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise CommandError('LibreOffice passou de 180s convertendo o currículo.') from error

        generated = workdir / f'{source.stem}.pdf'
        if done.returncode != 0 or not generated.exists():
            message = (done.stderr or done.stdout or b'').decode('utf-8', 'replace').strip()
            raise CommandError(f'Falha ao converter o currículo em PDF: {message or "sem saída"}')
        return generated
