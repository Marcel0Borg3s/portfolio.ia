"""Contrato do currículo: PDF para leitura, DOCX para edição.

O que importa aqui é o que o recrutador recebe ao clicar: o PDF abre no navegador e no
celular, e o DOCX continua baixável para quem quiser editar.
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from knowledge.services.links import cv_links
from profile_cv.models import Profile


class CVLinksTests(TestCase):
    def _profile(self, **files) -> Profile:
        return Profile.objects.create(personal_data='MARCELO BORGES\nCargo', **files)

    def test_sem_arquivo_nao_oferece_nada(self):
        profile = self._profile()
        links = cv_links(None, profile)
        self.assertFalse(links['available'])
        self.assertEqual(links['formats'], [])
        self.assertIsNone(links['view_url'])

    def test_so_docx_mantem_leitura_no_arquivo_principal(self):
        profile = self._profile(cv_file=SimpleUploadedFile('CV.docx', b'PK\x03\x04docx'))
        links = cv_links(None, profile)
        self.assertTrue(links['available'])
        self.assertEqual(links['formats'], ['docx'])
        self.assertTrue(links['view_url'].endswith(f'/profile_cv/{profile.pk}/cv/'))
        self.assertTrue(links['download_url'].endswith('?download=1'))
        self.assertIsNone(links['pdf_view_url'])

    def test_com_pdf_a_leitura_e_o_download_apontam_para_o_pdf(self):
        profile = self._profile(
            cv_file=SimpleUploadedFile('CV.docx', b'PK\x03\x04docx'),
            cv_pdf=SimpleUploadedFile('CV.pdf', b'%PDF-1.4\n%%EOF'),
        )
        links = cv_links(None, profile)
        self.assertEqual(links['formats'], ['pdf', 'docx'])
        self.assertTrue(links['view_url'].endswith(f'/profile_cv/{profile.pk}/cv/pdf/'))
        self.assertTrue(links['pdf_download_url'].endswith('/cv/pdf/?download=1'))
        self.assertTrue(links['download_url'].endswith('/cv/?download=1'))
        self.assertEqual(links['filename'], 'CV.docx')


class CVPDFEndpointTests(TestCase):
    def setUp(self):
        self.profile = Profile.objects.create(
            personal_data='MARCELO BORGES',
            cv_file=SimpleUploadedFile('CV.docx', b'PK\x03\x04docx'),
            cv_pdf=SimpleUploadedFile('CV.pdf', b'%PDF-1.4\n%%EOF'),
        )

    def test_pdf_abre_inline_no_navegador(self):
        response = self.client.get(reverse('profile-cv-pdf', kwargs={'pk': self.profile.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('inline', response['Content-Disposition'])
        self.assertIn('.pdf', response['Content-Disposition'])

    def test_pdf_com_download_vira_anexo(self):
        response = self.client.get(
            reverse('profile-cv-pdf', kwargs={'pk': self.profile.pk}) + '?download=1'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response['Content-Disposition'])

    def test_sem_pdf_responde_404(self):
        outro = Profile.objects.create(
            personal_data='SEM PDF',
            cv_file=SimpleUploadedFile('CV.docx', b'PK\x03\x04docx'),
        )
        response = self.client.get(reverse('profile-cv-pdf', kwargs={'pk': outro.pk}))
        self.assertEqual(response.status_code, 404)
