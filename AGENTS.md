# Instruções para um agente de IA montar este backend

Objetivo: deixar o backend do portfólio rodando na máquina do usuário, com o currículo indexado e
o assistente respondendo, sem mudar a arquitetura.

Leia antes de agir: [docs/arquitetura-rag.md](docs/arquitetura-rag.md) e
[docs/api-frontend.md](docs/api-frontend.md).

## O que é

Django 6 + DRF sobre MySQL. O app `knowledge` implementa o RAG: extrai texto do currículo
(PDF/DOCX), junta as seções do banco, fatia em trechos, gera embeddings e guarda o índice dentro do
próprio banco. A API entrega o payload da página do recrutador, o chat com sessão e o arquivo do
currículo para leitura e download.

## Pré-requisitos

- Python 3.13 ou superior e `uv`.
- MySQL 8 com um schema e um usuário com permissão nele (criar o banco por fora).
- Chave de um provedor compatível com OpenAI (OpenCode, DeepSeek, OpenAI) para embeddings e chat.
  Sem chave, o projeto sobe com o chat desativado.

## Passo a passo

1. `uv sync`
2. `cp .env.example .env` e preencha `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`,
   `DJANGO_SECRET_KEY`, `AI_API_KEY`, `AI_BASE_URL`, `EMBEDDING_MODEL`. Não invente credenciais:
   peça ao usuário. Nunca comite o `.env`.
3. `uv run python manage.py migrate`
4. `uv run python manage.py check`
5. `uv run python manage.py createsuperuser` (peça usuário e senha; não escolha por ele).
6. `uv run python manage.py runserver 127.0.0.1:8010`
7. Cadastre o conteúdo em `/admin/`: Perfil com o arquivo do currículo anexado, Experiências,
   Formação, Competências, Projetos e Certificações. A ordem na tela vem do campo `priority`
   (maior primeiro); nos projetos o `is_featured` vem antes.
8. `uv run python manage.py knowledge_reindex`
9. Valide com os critérios abaixo.

## Critérios de pronto

- `GET /api/v1/portfolio/` responde 200 com `candidate.cv.available` verdadeiro e seções
  preenchidas.
- `GET /api/v1/knowledge/status/` com `indexed` verdadeiro, `stale` falso e `ai.configured`
  verdadeiro.
- `POST /api/v1/knowledge/chat/` com `{"question": "Quais tecnologias o candidato domina?"}`
  devolve `answer` com citação e pelo menos uma fonte; sem `session_id`, a resposta traz um.
- Pergunta fora do escopo devolve `refused: true` e `sources` vazio.
- `GET /api/v1/profile_cv/<id>/cv/` entrega o arquivo inline e, com `?download=1`, como anexo.
- `uv run python manage.py test --settings=core.test_settings` passa (usa SQLite em memória).

## Regras e armadilhas

- Não troque MySQL por SQLite na configuração de desenvolvimento; os testes já têm settings
  próprios (`core/test_settings.py`), porque o usuário do banco não pode criar `test_portfolio`.
- Alterou modelo: `makemigrations` e `migrate`. Alterou conteúdo, prompt ou currículo: rode
  `knowledge_reindex`.
- Se subir o servidor com `--noreload`, reinicie depois de mexer em `knowledge/services/`, senão o
  `status` continua calculando com o código antigo.
- Não comite `.env`, `media/`, `staticfiles/` e `__pycache__/`.
- Reindexação consome chamadas de API: não rode em laço nem em teste automatizado.
- Respostas do chat custam requisição por pergunta; em produção mantenha o throttle ligado e o
  `KNOWLEDGE_REINDEX_TOKEN` definido.
