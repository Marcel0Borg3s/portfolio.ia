# Contrato do backend para o frontend

Este documento é o handoff para o projeto de frontend, que vive em outra pasta e
outra porta. Ele descreve o que consumir, o que renderizar em cada estado e como
subir os dois lados sem briga de CORS.

Implementação de referência: `~/projects/HAVYA/portfolio_web`
(React + Vite + TypeScript + Tailwind), com personalização em `src/config/site.ts`
e nas cores de `src/index.css`.

## Como rodar os dois lados

Backend (este repositório):

```
cd ~/projects/HAVYA/portf_mb
uv sync
uv run python manage.py migrate
uv run python manage.py knowledge_reindex
uv run python manage.py runserver 127.0.0.1:8000
```

Frontend (projeto separado, sugestão de pasta `~/projects/HAVYA/portfolio_web`):

```
npm create vite@latest . -- --template react-ts   # ou next, como preferir
npm install
npm run dev                                        # Vite sobe em http://localhost:5173
```

Origens já liberadas por padrão no backend: `http://localhost:5173`,
`http://127.0.0.1:5173`, `http://localhost:3000`, `http://127.0.0.1:3000`.
Outra porta ou domínio: `DJANGO_CORS_ORIGINS=http://localhost:4200` no `.env`.

Se o front usar cookies de sessão do admin, ele precisa estar nesta mesma origem
ou em `DJANGO_CSRF_TRUSTED_ORIGINS`. A API pública do portfólio não usa cookie,
então para o front isso não é necessário.

## Contrato gerado

- `GET /api/schema/` devolve o OpenAPI 3 em YAML.
- `GET /api/docs/` é o Swagger UI e `GET /api/redoc/` o ReDoc.
- `GET /api/health/` responde `{"status": "ok"}` sem tocar em banco nem em IA, para
  o front mostrar um indicador de conexão.

No projeto do front, gere os tipos direto do schema:

```
npx openapi-typescript http://127.0.0.1:8000/api/schema/ -o src/types/api.d.ts
```

Os `responses` dos endpoints de leitura estão anotados como objeto livre no
schema, então a fonte de verdade dos campos é este documento. Os corpos de
requisição (chat, reindex, upload do currículo) são tipados no OpenAPI.

## Uma chamada para a página inteira

`GET /api/v1/portfolio/`

```json
{
  "candidate": {
    "profile": {
      "id": "3cd73670-c4e0-4866-8e82-3fa61272b4ed",
      "personal_data": "MARCELO BORGES\nAnalista de Processos e Automação...",
      "personal_show": "Atuo em processos administrativos sujeitos a norma...",
      "cv_updated_at": "2026-12-10T16:10:00-03:00",
      "created_at": "2026-12-10T16:10:00-03:00",
      "updated_at": "2026-12-10T16:10:00-03:00",
      "cv": {
        "available": true,
        "filename": "CV.docx",
        "formats": ["pdf", "docx"],
        "view_url": "http://127.0.0.1:8000/api/v1/profile_cv/<id>/cv/pdf/",
        "download_url": "http://127.0.0.1:8000/api/v1/profile_cv/<id>/cv/?download=1",
        "pdf_view_url": "http://127.0.0.1:8000/api/v1/profile_cv/<id>/cv/pdf/",
        "pdf_download_url": "http://127.0.0.1:8000/api/v1/profile_cv/<id>/cv/pdf/?download=1"
      }
    },
    "cv": { "available": true, "filename": "CV.docx", "formats": ["pdf", "docx"],
            "view_url": "...", "download_url": "...",
            "pdf_view_url": "...", "pdf_download_url": "..." }
  },
  "sections": {
    "experience": [
      { "id": "...", "profissional_exp": "LMP Certificações, abr/2024 a set/2026...", "priority": 30,
        "created_at": "...", "updated_at": "..." }
    ],
    "education": [
      { "id": "...", "institution": "Anhanguera Educacional", "course": "Gestão de Recursos Humanos",
        "level": "Superior (graduação)", "start_year": 2007, "end_year": 2009,
        "description": "", "priority": 10, "created_at": "...", "updated_at": "..." }
    ],
    "skills": [
      { "id": "...", "name": "Desenvolvimento e automação", "category": "backend", "level": "",
        "description": "Python, Django, APIs REST...", "created_at": "...", "updated_at": "..." }
    ],
    "projects": [
      { "id": "...", "title": "Havya Control", "description": "Sistema web de controle de processos...",
        "technologies": "Python, Django, PostgreSQL, APIs REST", "repository_url": "",
        "deploy_url": "", "secondary_url": "https://github.com/Marcel0Borg3s/portfolio_web",
        "secondary_label": "Frontend", "is_featured": true,
        "image_url": "http://127.0.0.1:8000/media/projects/havya-control-visao-geral.png",
        "image_alt": "Painel de visão geral do Havya Control...", "priority": 20,
        "created_at": "...", "updated_at": "..." }
    ],
    "certifications": [
      { "id": "...", "name": "Python", "issuer": "IFMG", "issue_date": null,
        "credential_url": "", "description": "Formação continuada.", "priority": 14,
        "...": "..." }
    ]
  },
  "assistant": {
    "ready": true,
    "chat_endpoint": "http://127.0.0.1:8000/api/v1/knowledge/chat/",
    "chat_method": "POST",
    "status_endpoint": "http://127.0.0.1:8000/api/v1/knowledge/status/",
    "configured": true,
    "provider": "openai-compatible",
    "model": "deepseek-v4.1-flash",
    "profile_from_database": false
  },
  "knowledge": {
    "indexed": true,
    "stale": false,
    "sources": 7,
    "chunks": 18,
    "embedding_model": "text-embedding-3-small",
    "sections": [{ "kind": "cv", "title": "Currículo (CV.docx)", "chars": 5854 }],
    "last_run": { "id": "...", "status": "ok", "sources": 7, "chunks": 18,
                  "embedding_model": "text-embedding-3-small",
                  "finished_at": "2026-12-10T19:11:37+00:00", "warning": "" },
    "warnings": []
  }
}
```

Regras de renderização:

- `candidate.profile` pode ser `null` (banco vazio). Nesse caso a página mostra um
  estado vazio e esconde o chat.
- `candidate.cv.available` decide se os botões do currículo aparecem. Use `view_url` no
  botão de leitura: ele aponta para o PDF quando existe, porque é o formato que o navegador
  e o celular abrem na hora, e cai para o arquivo principal quando não há PDF.
  `pdf_download_url` é o download do PDF e `download_url` o do DOCX, o mesmo arquivo que
  alimenta o assistente. `formats` diz o que existe de fato, então a interface só mostra o
  botão do formato publicado. `cv_file` e `cv_pdf` no perfil são somente escrita.
- `experience`, `skills` e `projects` são textos corridos por item: renderize como
  card ou lista, sem tentar quebrar em campos que não existem.
- A ordem das listas já vem da API. Em `experience`, `projects` e `certifications` o
  campo `priority` (maior primeiro) define a ordem de interesse, e nos projetos
  `is_featured` vem antes. O dono do portfólio reordena no admin, sem tocar no front.
- `education` tem campos separados (`course`, `institution`, `level`,
  `start_year`, `end_year`, `description`) e `priority`. `start_year` pode ser nulo quando a
  fonte só informa o ano de conclusão; `end_year` nulo significa em andamento sem previsão e
  `end_year` no futuro é curso em andamento com término previsto.
- `projects.is_featured` marca o que vai para o topo e `priority` ordena o resto.
- Cada projeto pode trazer `repository_url`, `deploy_url` e `secondary_url` com
  `secondary_label`; renderize cada um como link quando existir.
- `projects.image_url` aponta para o endpoint `projects/<id>/image/` (pode ser nula),
  porque `/media/` não é público em produção, e `image_alt` traz o texto alternativo. O
  upload de `projects.image` é só escrita.
- `certifications.issue_date` pode ser nulo.

## Conversa

`POST /api/v1/knowledge/chat/`

```json
{ "question": "Quais tecnologias o candidato domina?", "session_id": null }
```

`session_id` é opcional. Sem ele, o backend cria uma sessão e devolve no campo
`session_id`; guarde no `sessionStorage` e reenvie nos próximos turnos.

Resposta 200:

```json
{
  "session_id": "eb67228d-5ff6-4a45-b3d3-856f5241ec69",
  "question": "Quais tecnologias o candidato domina?",
  "answer": "O candidato domina Python, Django, APIs REST, Git e GitHub, Docker, Linux... (Fonte: Competências técnicas)",
  "refused": false,
  "model": "deepseek-v4.1-flash",
  "search_question": null,
  "sources": [
    {
      "kind": "skill",
      "title": "Competências técnicas",
      "ref": "skill:all",
      "page": null,
      "snippet": "Competências técnicas: - Desenvolvimento e automação...",
      "distance": 0.4776,
      "coverage": 0.0
    }
  ],
  "history_url": "http://127.0.0.1:8000/api/v1/knowledge/chat/eb67228d.../"
}
```

- `refused: true` significa que a pergunta saiu do escopo do currículo. O texto
  vem fixo e `sources` vem vazio: renderize como aviso, não como erro.
- `search_question` só vem preenchido quando a pergunta foi reescrita a partir do
  histórico ("e a formação?"). Serve para depurar, não precisa aparecer.
- `sources[].page` só existe quando a fonte é PDF; `snippet` é o trecho usado.
- Cada item de `sources` é uma fonte consultada, e o conjunto se repete por
  resposta: use para montar os chips de fonte abaixo da resposta.

Histórico e nova conversa:

```
GET    /api/v1/knowledge/chat/<session_id>/   -> {session_id, count, turns: [{id, question, answer, sources, created_at}], cv}
DELETE /api/v1/knowledge/chat/<session_id>/   -> 204
```

Guarde o `session_id` para retomar a conversa depois de recarregar a página.

## Estado do conhecimento

`GET /api/v1/knowledge/status/` devolve o mesmo bloco `knowledge` acima mais
`ai.configured`, `cv` e `last_run`. Use para:

- `indexed: false` -> o chat não responde; mostre "base de conhecimento em
  construção" e desative o campo de pergunta.
- `stale: true` -> o currículo mudou depois da última indexação; o ideal é rodar
  `knowledge_reindex`.
- `ai.configured: false` -> falta chave de IA no backend; mostre o aviso em vez de
  deixar o usuário perguntar e receber 503.

## Erros

| Código HTTP | Corpo | Quando acontece | O que o front faz |
|-------------|-------|-----------------|-------------------|
| 400 | `{"detail": "...", "code": "invalid_question"}` | pergunta vazia ou longa demais | valide antes de enviar |
| 403 | `{"detail": "..."}` | escrita sem login staff | esconda as ações de edição |
| 404 | `{"detail": "...", "code": "session_not_found"}` | session_id desconhecido | comece uma sessão nova |
| 429 | `{"detail": "..."}` | limite de requisições por IP | mostre "aguarde alguns segundos" |
| 503 | `{"detail": "...", "code": "empty_index"}` | índice vazio | peça para indexar |
| 503 | `{"detail": "...", "code": "ai_error"}` | chave ou provedor de IA fora | avise indisponibilidade temporária |

## Estados do avatar

O backend é síncrono, então o avatar é uma máquina de estados do front:

```
idle -> thinking   ao disparar o POST do chat
thinking -> typing ao receber a resposta (efeito de digitação)
typing -> speaking se houver TTS local
speaking -> idle   ao terminar
thinking -> idle   em caso de 4xx/5xx, com mensagem de erro
```

## Acessibilidade e detalhes de UI que já estão resolvidos no backend

- Os textos vêm em português do Brasil, sem markdown e sem asteriscos.
- Datas em ISO 8601 com fuso (`America/Sao_Paulo`); formate no front.
- O currículo é servido com `Content-Disposition: inline` para PDF e
  `attachment` quando `?download=1`.
- Listas não são paginadas (o portfólio tem poucos itens); o schema não tem
  `next`/`previous`.
- O chat tem limite de 30 requisições por minuto por IP e leitura 120 por minuto.

## Upload do currículo (quando fizer sentido no front do candidato)

`PATCH /api/v1/profile_cv/<id>/` com `multipart/form-data`, campo `cv_file`,
requer login staff. Aceita `.pdf`, `.docx`, `.txt` e `.md` até 10 MB. Depois do
upload, chame `POST /api/v1/knowledge/reindex/` (com `{"force": true}` para
reconstruir mesmo sem mudança de conteúdo) e recarregue `/portfolio/`.

## Checklist do projeto de frontend

- [ ] `VITE_API_URL=http://127.0.0.1:8000` (ou equivalente no Next) fora do código
- [ ] tipos gerados do `/api/schema/`
- [ ] um único fetch em `/api/v1/portfolio/` no carregamento da página
- [ ] `session_id` no `sessionStorage`, não no `localStorage` (é por sessão)
- [ ] estados: carregando, vazio, índice não pronto, IA indisponível, recusa
- [ ] botões de CV só quando `cv.available`
- [ ] origem do front registrada em `DJANGO_CORS_ORIGINS` no deploy
