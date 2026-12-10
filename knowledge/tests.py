"""Testes do serviço de conhecimento (RAG sobre o currículo).

Rodar sem rede e sem MySQL:

    uv run python manage.py test knowledge --settings=core.test_settings

Rodar o fluxo real (embeddings + LLM de verdade) contra o CV de exemplo do ai_integ:

    KNOWLEDGE_LIVE_TEST=1 uv run python manage.py test knowledge.tests.LiveRagTests \
        --settings=core.test_settings -v 2
"""

from __future__ import annotations

import os
import tempfile
import unittest
import uuid
import zipfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from rest_framework.test import APIClient

from conversation.models import Conversation
from education.models import Education
from experience.models import Experience
from knowledge.models import Chunk, IndexRun, KnowledgeSource
from knowledge.services import ai, index, rag
from knowledge.services.extract import UnsafeDocumentError, extract_pages
from knowledge.services.retrieval import HybridRetriever
from knowledge.services.text import (
    clean_text,
    fold_accents,
    query_phrases,
    split_text,
    stem_tokens,
    tokenize,
)
from knowledge.views import ChatDayThrottle, _ai_error_detail, _safe_error
from profile_cv.models import Profile
from skills.models import Skill

CV_TEXT = """Marcelo Borges
Analista de sistemas e desenvolvedor backend.

Experiencia: desenvolvimento de APIs em Python e Django no Instituto Nacional de Metrologia.
Atuacao com MySQL, Docker e integracao de modelos de linguagem em fluxos de atendimento.

Formacao: Tecnologia em Analise e Desenvolvimento de Sistemas.
Competencias: Python, Django, MySQL, Docker, LangChain.
"""


def make_profile(with_cv: str | None = CV_TEXT) -> Profile:
    profile = Profile.objects.create(
        personal_data='Marcelo Borges, Campinas-SP, desenvolvedor backend.',
        personal_show='Construo APIs e integro IA em produtos reais.',
    )
    if with_cv is not None:
        upload = SimpleUploadedFile('cv.txt', with_cv.encode('utf-8'), content_type='text/plain')
        profile.cv_file.save('cv.txt', upload, save=True)
    return profile


def seed_sections() -> None:
    Experience.objects.create(
        profissional_exp='Desenvolvedor backend no Inmetro: APIs REST em Python e Django.'
    )
    Education.objects.create(
        institution='Universidade Paulista',
        course='Analise e Desenvolvimento de Sistemas',
        level='graduacao',
        start_year=2019,
        end_year=2022,
    )
    Skill.objects.create(name='Python', category='backend', level='avancado')
    Skill.objects.create(name='Kubernetes', category='infra', level='basico')


class TextToolsTests(TestCase):
    def test_clean_text_normalizes_tabs_and_blank_lines(self):
        self.assertEqual(clean_text('a\tb\n\n\n\nc'), 'a b\n\nc')

    def test_split_text_respects_size_and_keeps_overlap(self):
        text = '\n\n'.join(f'Paragrafo numero {i} com algum conteudo relevante.' for i in range(40))
        chunks = split_text(text, chunk_size=300, overlap=80)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 300)

    def test_split_text_short_text_is_single_chunk(self):
        self.assertEqual(split_text('Texto curto.', chunk_size=1000), ['Texto curto.'])

    def test_query_phrases_ignores_stopword_edges(self):
        phrases = query_phrases('qual o medo do sucesso?')
        self.assertIn('medo do sucesso', phrases)
        self.assertNotIn('o medo', phrases)

    def test_tokenize_drops_stopwords_and_short_words(self):
        tokens = tokenize('o candidato tem Django e MySQL')
        self.assertEqual(tokens, {'candidato', 'django', 'mysql'})

    def test_stem_tokens_match_plural_and_gender(self):
        self.assertEqual(stem_tokens('experiencias'), stem_tokens('experiência'))
        self.assertEqual(stem_tokens('profissionais'), stem_tokens('profissional'))

    def test_fold_accents_keeps_letters(self):
        self.assertEqual(fold_accents('Competências Técnicas'), 'competencias tecnicas')


class ExtractTests(TestCase):
    def test_extract_txt(self):
        with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as handle:
            handle.write(CV_TEXT)
            path = Path(handle.name)
        try:
            pages = extract_pages(path)
            self.assertEqual(len(pages), 1)
            self.assertIn('Django', pages[0].text)
        finally:
            path.unlink()

    def test_extract_docx(self):
        from docx import Document

        document = Document()
        document.add_paragraph('Curriculo de teste')
        document.add_paragraph('Experiencia com Django REST Framework.')
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as handle:
            path = Path(handle.name)
        document.save(str(path))
        try:
            pages = extract_pages(path)
            self.assertIn('Django REST Framework', pages[0].text)
        finally:
            path.unlink()


class IndexTests(TestCase):
    def setUp(self):
        make_profile()
        seed_sections()

    def test_reindex_creates_sources_and_chunks(self):
        run = index.reindex()
        self.assertEqual(run.status, IndexRun.STATUS_OK)
        self.assertGreaterEqual(run.sources, 5)
        self.assertGreater(run.chunks, 0)
        self.assertEqual(Chunk.objects.count(), run.chunks)

        kinds = set(KnowledgeSource.objects.values_list('kind', flat=True))
        self.assertIn(KnowledgeSource.KIND_CV, kinds)
        self.assertIn(KnowledgeSource.KIND_EXPERIENCE, kinds)
        self.assertIn(KnowledgeSource.KIND_SKILL, kinds)

    def test_reindex_is_idempotent_when_nothing_changed(self):
        first = index.reindex()
        second = index.reindex()
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(IndexRun.objects.count(), 1)

    def test_reindex_without_content_raises(self):
        Profile.objects.all().delete()
        Experience.objects.all().delete()
        Education.objects.all().delete()
        Skill.objects.all().delete()
        with self.assertRaises(index.KnowledgeIndexError):
            index.reindex(force=True)

    def test_index_status_reports_sections_and_ai(self):
        index.reindex()
        status = index.index_status()
        self.assertTrue(status['indexed'])
        self.assertFalse(status['stale'])
        titles = [section['title'] for section in status['sections']]
        self.assertIn('Competências técnicas', titles)


class RetrievalTests(TestCase):
    def setUp(self):
        make_profile()
        seed_sections()
        index.reindex()
        self.retriever = HybridRetriever.from_database()

    def test_finds_chunk_by_term(self):
        question = 'Qual experiencia com Kubernetes?'
        vector = ai.get_embedder().embed([question])[0]
        hits = self.retriever.search(question, vector)
        self.assertTrue(hits)
        self.assertTrue(any('Kubernetes' in hit.candidate.content for hit in hits))

    def test_finds_chunk_by_exact_phrase(self):
        hits = self.retriever.search('Instituto Nacional de Metrologia')
        self.assertTrue(hits)
        self.assertIn('Metrologia', hits[0].candidate.content)

    def test_unrelated_question_returns_nothing(self):
        question = 'receita de bolo de chocolate com morango'
        vector = ai.get_embedder().embed([question])[0]
        self.assertEqual(self.retriever.search(question, vector), [])


class ChatTests(TestCase):
    def setUp(self):
        make_profile()
        seed_sections()
        index.reindex()

    def test_answer_is_grounded_and_records_sources(self):
        result = rag.answer_question('Qual a experiencia com Python e Django?')
        self.assertFalse(result.refused)
        self.assertIn('Com base no curriculo', result.answer.replace('í', 'i'))
        self.assertTrue(result.sources)
        self.assertEqual(Conversation.objects.count(), 1)
        stored = Conversation.objects.get()
        self.assertEqual(stored.session_id, result.session_id)
        self.assertTrue(stored.source_refs)

    def test_session_keeps_history(self):
        first = rag.answer_question('Onde o candidato trabalhou?')
        second = rag.answer_question('E qual era a stack?', session_id=first.session_id)
        self.assertEqual(first.session_id, second.session_id)
        self.assertEqual(Conversation.objects.filter(session_id=first.session_id).count(), 2)

        history = rag.session_history(first.session_id)
        self.assertEqual(history['count'], 2)
        self.assertEqual(history['turns'][0]['question'], 'Onde o candidato trabalhou?')

    def test_out_of_scope_question_refuses(self):
        result = rag.answer_question('Qual a previsao do tempo para amanha?')
        self.assertTrue(result.refused)
        self.assertEqual(result.answer, rag.NO_ANSWER)
        self.assertFalse(result.sources)

    def test_clear_session(self):
        result = rag.answer_question('Onde o candidato trabalhou?')
        self.assertEqual(rag.clear_session(result.session_id), 1)
        self.assertEqual(Conversation.objects.count(), 0)

    def test_empty_index_raises(self):
        KnowledgeSource.objects.all().delete()
        with self.assertRaises(rag.EmptyIndexError):
            rag.answer_question('Qualquer coisa')


class ApiTests(TestCase):
    def setUp(self):
        self.profile = make_profile()
        seed_sections()
        index.reindex()

    def test_status_endpoint(self):
        response = self.client.get('/api/v1/knowledge/status/')
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['indexed'])
        self.assertTrue(payload['cv']['available'])
        self.assertIn('view_url', payload['cv'])

    def test_chat_endpoint_returns_sources_and_session(self):
        response = self.client.post(
            '/api/v1/knowledge/chat/',
            {'question': 'Quais competencias tecnicas o candidato tem?'},
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['answer'])
        self.assertTrue(payload['sources'])
        self.assertTrue(payload['history_url'].endswith('/'))

        session = payload['session_id']
        history = self.client.get(f'/api/v1/knowledge/chat/{session}/')
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()['count'], 1)

    def test_chat_validates_empty_question(self):
        response = self.client.post(
            '/api/v1/knowledge/chat/', {'question': '   '}, content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)

    def test_session_not_found_and_delete(self):
        missing = uuid.uuid4()
        self.assertEqual(self.client.get(f'/api/v1/knowledge/chat/{missing}/').status_code, 404)
        self.assertEqual(self.client.delete(f'/api/v1/knowledge/chat/{missing}/').status_code, 404)

    def test_cv_file_is_served_inline_and_as_attachment(self):
        url = f'/api/v1/profile_cv/{self.profile.pk}/cv/'
        inline = self.client.get(url)
        self.assertEqual(inline.status_code, 200)
        self.assertIn('inline', inline.headers.get('Content-Disposition', 'inline'))
        attachment = self.client.get(f'{url}?download=1')
        self.assertEqual(attachment.status_code, 200)
        self.assertIn('attachment', attachment.headers['Content-Disposition'])

    def test_cv_file_404_without_cv(self):
        profile = Profile.objects.create(personal_data='Sem CV')
        response = self.client.get(f'/api/v1/profile_cv/{profile.pk}/cv/')
        self.assertEqual(response.status_code, 404)

    def test_portfolio_overview_aggregates_everything(self):
        response = self.client.get('/api/v1/portfolio/')
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['candidate']['cv']['available'])
        self.assertEqual(len(payload['sections']['skills']), 2)
        self.assertTrue(payload['assistant']['ready'])
        self.assertEqual(payload['knowledge']['sources'], KnowledgeSource.objects.count())

    def test_profile_serializer_exposes_cv_links(self):
        response = self.client.get(f'/api/v1/profile_cv/{self.profile.pk}/')
        payload = response.json()
        self.assertTrue(payload['cv']['available'])
        self.assertIn(f'/api/v1/profile_cv/{self.profile.pk}/cv/', payload['cv']['view_url'])

    def test_profile_rejects_unsupported_cv_format(self):
        owner = get_user_model().objects.create_user('owner', password='x', is_staff=True)
        self.client.force_login(owner)
        response = self.client.post(
            '/api/v1/profile_cv/',
            {
                'personal_data': 'Perfil com anexo inválido',
                'cv_file': SimpleUploadedFile('cv.exe', b'binario'),
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('cv_file', response.json())

    @override_settings(DEBUG=True)
    def test_reindex_endpoint(self):
        response = self.client.post(
            '/api/v1/knowledge/reindex/', {}, content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['indexed'])

    @override_settings(KNOWLEDGE_REINDEX_TOKEN='segredo')
    def test_reindex_requires_token_when_configured(self):
        denied = self.client.post(
            '/api/v1/knowledge/reindex/', {}, content_type='application/json'
        )
        self.assertEqual(denied.status_code, 403)
        allowed = self.client.post(
            '/api/v1/knowledge/reindex/',
            {},
            content_type='application/json',
            HTTP_X_REINDEX_TOKEN='segredo',
        )
        self.assertEqual(allowed.status_code, 200)

    def test_sources_endpoint(self):
        response = self.client.get('/api/v1/knowledge/sources/')
        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json()['count'], 0)


LIVE_CV = Path('/home/mb/projects/ai_integ/documents/CV.docx')


@unittest.skipUnless(
    os.getenv('KNOWLEDGE_LIVE_TEST') == '1' and LIVE_CV.exists(),
    'Teste real desativado (defina KNOWLEDGE_LIVE_TEST=1 e tenha o CV.docx do ai_integ).',
)
class LiveRagTests(TestCase):
    """Fluxo completo com embeddings e LLM de verdade."""

    def test_real_pipeline_answers_from_cv(self):
        profile = Profile.objects.create(personal_data='Curriculo real usado no teste.')
        with LIVE_CV.open('rb') as handle:
            profile.cv_file.save(
                LIVE_CV.name,
                SimpleUploadedFile(LIVE_CV.name, handle.read()),
                save=True,
            )

        with override_settings(KNOWLEDGE_FAKE_AI=False):
            ai._embedder_for.cache_clear()
            run = index.reindex(force=True)
            print(f'\n[LIVE] indice: {run.sources} secoes, {run.chunks} trechos, {run.embedding_model}')

            questions = [
                'Quais experiencias profissionais o candidato tem?',
                'Quais tecnologias e ferramentas o candidato domina?',
                'Qual a formacao academica do candidato?',
            ]
            session_id = None
            for question in questions:
                result = rag.answer_question(question, session_id=session_id)
                session_id = result.session_id
                print(f'\n[LIVE] P: {question}')
                print(f'[LIVE] R: {result.answer}')
                print(f'[LIVE] fontes: {[source.title for source in result.sources]}')
                self.assertFalse(result.refused, f'Recusou: {result.answer}')
                self.assertTrue(result.answer)

            self.assertEqual(Conversation.objects.filter(session_id=session_id).count(), 3)

        ai._embedder_for.cache_clear()


class PermissionsTests(TestCase):
    """Leitura pública, escrita só para staff."""

    def setUp(self):
        self.owner = get_user_model().objects.create_user(
            'owner', password='x', is_staff=True
        )

    def test_anonymous_can_read(self):
        Skill.objects.create(name='Python')
        self.assertEqual(self.client.get('/api/v1/skills/').status_code, 200)

    def test_anonymous_cannot_write(self):
        response = self.client.post('/api/v1/skills/', {'name': 'Go'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Skill.objects.exists())

    def test_staff_can_write(self):
        self.client.force_login(self.owner)
        response = self.client.post('/api/v1/skills/', {'name': 'Go'})
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Skill.objects.filter(name='Go').exists())

    def test_conversation_and_aiconfiguration_are_admin_only(self):
        self.assertEqual(self.client.get('/api/v1/conversation/').status_code, 403)
        self.assertEqual(self.client.get('/api/v1/aiconfiguration/').status_code, 403)

    def test_staff_uploads_cv_and_profile_answer_hides_file_field(self):
        profile = make_profile(with_cv=None)
        client = APIClient()
        client.force_authenticate(self.owner)
        response = client.patch(
            f'/api/v1/profile_cv/{profile.pk}/',
            {'cv_file': SimpleUploadedFile('cv2.txt', b'Python Django')},
            format='multipart',
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertNotIn('cv_file', payload)
        self.assertTrue(payload['cv']['available'])
        self.assertIsNotNone(payload['cv_updated_at'])
        profile.refresh_from_db()
        self.assertTrue(profile.cv_file.name.endswith('cv2.txt'))


class CorsTests(TestCase):
    """O frontend roda em outro projeto e outra porta."""

    def test_allowed_origin_receives_header(self):
        response = self.client.get('/api/health/', HTTP_ORIGIN='http://localhost:5173')
        self.assertEqual(response['Access-Control-Allow-Origin'], 'http://localhost:5173')

    def test_unknown_origin_receives_no_header(self):
        response = self.client.get('/api/health/', HTTP_ORIGIN='http://invasor.example')
        self.assertNotIn('Access-Control-Allow-Origin', response)

    def test_preflight_for_chat(self):
        response = self.client.options(
            '/api/v1/knowledge/chat/',
            HTTP_ORIGIN='http://localhost:5173',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST',
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS='content-type',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('POST', response['Access-Control-Allow-Methods'])
        self.assertIn('content-type', response['Access-Control-Allow-Headers'].lower())


class ContractTests(TestCase):
    """Health, schema OpenAPI e documentação: o contrato do frontend."""

    def test_health(self):
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')

    def test_openapi_schema_is_generated(self):
        response = self.client.get('/api/schema/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('portfolio.ia API', content)
        self.assertIn('/api/v1/portfolio/', content)
        self.assertIn('/api/v1/knowledge/chat/', content)

    def test_swagger_and_redoc_pages(self):
        self.assertEqual(self.client.get('/api/docs/').status_code, 200)
        self.assertEqual(self.client.get('/api/redoc/').status_code, 200)


class SecurityTests(TestCase):
    """Controles de custo, validação de upload e vazamento de erro."""

    def setUp(self):
        self.owner = get_user_model().objects.create_user(
            'owner',
            password='x',
            is_staff=True,
        )
        self.profile = make_profile(with_cv=None)

    @override_settings(DEBUG=False, KNOWLEDGE_REINDEX_TOKEN='')
    def test_reindex_is_closed_in_production_without_token(self):
        response = self.client.post(
            '/api/v1/knowledge/reindex/', {}, content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)

    @override_settings(DEBUG=True)
    def test_reindex_is_open_in_development_without_token(self):
        seed_sections()
        response = self.client.post(
            '/api/v1/knowledge/reindex/', {}, content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)

    def test_reindex_token_comparison_rejects_prefix(self):
        with override_settings(KNOWLEDGE_REINDEX_TOKEN='segredo-longo'):
            response = self.client.post(
                '/api/v1/knowledge/reindex/',
                {},
                content_type='application/json',
                HTTP_X_REINDEX_TOKEN='segredo',
            )
        self.assertEqual(response.status_code, 403)

    def test_daily_chat_throttle_blocks_the_second_call(self):
        cache.clear()
        request = RequestFactory().post('/api/v1/knowledge/chat/')
        request.user = AnonymousUser()
        throttle = ChatDayThrottle()
        throttle.num_requests = 1
        throttle.duration = 86400
        self.assertTrue(throttle.allow_request(request, None))
        self.assertFalse(throttle.allow_request(request, None))
        cache.clear()

    def test_upload_rejects_pdf_with_html_inside(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        response = client.post(
            '/api/v1/profile_cv/',
            {
                'personal_data': 'Perfil com anexo falso',
                'cv_file': SimpleUploadedFile('cv.pdf', b'<html><script>x</script></html>'),
            },
            format='multipart',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('cv_file', response.json())

    def test_upload_accepts_real_pdf_signature(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        response = client.post(
            '/api/v1/profile_cv/',
            {
                'personal_data': 'Perfil com PDF',
                'cv_file': SimpleUploadedFile('cv.pdf', b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\n'),
            },
            format='multipart',
        )
        self.assertEqual(response.status_code, 201)

    def test_error_messages_do_not_leak_keys(self):
        message = _safe_error(RuntimeError('Incorrect API key provided: sk-live-abcdef1234567890'))
        self.assertNotIn('sk-live-abcdef1234567890', message)
        self.assertIn('***', message)

    @override_settings(DEBUG=False)
    def test_ai_error_detail_is_generic_in_production(self):
        self.assertEqual(
            _ai_error_detail(RuntimeError('falha interna do provedor')),
            'O assistente está indisponível agora.',
        )

    def test_docx_zip_bomb_is_rejected(self):
        from knowledge.services import config as kconfig

        fd, path = tempfile.mkstemp(suffix='.docx')
        os.close(fd)
        try:
            with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(
                    'word/document.xml',
                    b'\x00' * (kconfig.MAX_DOCX_ENTRY_UNCOMPRESSED + 1),
                )
            with self.assertRaises(UnsafeDocumentError):
                extract_pages(path)
        finally:
            os.unlink(path)
