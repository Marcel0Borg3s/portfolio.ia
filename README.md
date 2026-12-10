# Portfólio de Desenvolvedor com Inteligência Artificial

[Português](#português) | [English](#english)

---

## Português

Um portfólio profissional que funciona como currículo vivo. Em vez de uma página estática, o recrutador encontra o arquivo do currículo para ler e baixar, as seções do perfil organizadas e um assistente que responde perguntas sobre a trajetória do candidato, sempre citando de onde tirou a informação.

A ideia é simples e aberta: quem clonar o projeto sobe o próprio currículo, a IA lê o arquivo e as seções cadastradas, e qualquer pessoa pode ter um portfólio com IA no ar. Este repositório é o backend; o frontend é um projeto separado, também aberto.

O que o recrutador vê:

- o currículo em PDF ou DOCX, com botão de abrir e de baixar;
- perfil, experiências, formação, competências, projetos e certificações, na ordem de interesse definida pelo dono do portfólio;
- o assistente em destaque, fixo na lateral no desktop e na barra inferior no celular, que responde apenas com base no currículo e avisa quando a resposta não está lá.

### Principais Funcionalidades

- Portfólio profissional online e interativo.
- Currículo em PDF ou DOCX anexado ao perfil, disponível para visualizar e baixar.
- Assistente de IA para responder perguntas sobre experiências profissionais e habilidades,
  sempre com citação da fonte consultada.
- Conversa com continuidade: a sessão é retomada pelo `session_id`.
- Informações profissionais estruturadas e armazenadas em banco de dados.
- Instruções de IA configuráveis (system prompt).
- API REST para comunicação entre frontend e backend.
- Personagem do assistente com estados de ocioso, pensando e digitando.
- Ordem de interesse configurável nas experiências e nos projetos, sem tocar no código.
- Perfil, projetos, formação acadêmica e certificações personalizáveis.

### Currículo e assistente (RAG)

O currículo anexado ao perfil e as seções do banco viram uma base de conhecimento única.
O backend extrai o texto, divide em trechos, gera embeddings e guarda o índice no próprio
banco. A busca é híbrida (vetor + lexical + expressão literal) e a resposta é travada no
contexto: se a informação não estiver no currículo, o assistente recusa em vez de inventar.

Endpoints principais:

| Método | Rota | Para que serve |
|--------|------|----------------|
| GET | `/api/v1/portfolio/` | perfil, seções, currículo e estado do assistente numa chamada |
| GET | `/api/v1/knowledge/status/` | estado do índice |
| POST | `/api/v1/knowledge/chat/` | pergunta com `session_id` opcional |
| GET | `/api/v1/knowledge/chat/<session>/` | histórico da conversa |
| POST | `/api/v1/knowledge/reindex/` | reconstrói o índice |
| GET | `/api/v1/profile_cv/<id>/cv/` | visualiza o currículo; `?download=1` baixa |

Construção do índice:

    uv run python manage.py knowledge_reindex
    uv run python manage.py knowledge_reindex --status

O desenho completo, as decisões e as limitações estão em
[docs/arquitetura-rag.md](docs/arquitetura-rag.md).

### Frontend em projeto separado

O frontend vive em outro repositório e outra origem. O backend já entrega o necessário
para começar:

- CORS liberado para as origens de desenvolvimento (`DJANGO_CORS_ORIGINS`);
- contrato OpenAPI em `/api/schema/`, Swagger em `/api/docs/` e ReDoc em `/api/redoc/`;
- `GET /api/health/` para o front checar a conexão;
- leitura e chat públicos, escrita só para usuário staff.

O handoff completo, campo por campo e estado por estado, está em
[docs/api-frontend.md](docs/api-frontend.md).

### Tecnologias Utilizadas

#### Backend

- Python
- Django
- Django REST Framework
- MySQL (mysqlclient)
- PostgreSQL (planejado)
- OpenAI API / DeepSeek API
- Embeddings e busca híbrida para o RAG (`text-embedding-3-small`)
- pypdf e python-docx (extração do currículo)

#### Frontend

- React, TypeScript e Tailwind CSS (projeto separado: [portfolio_web](https://github.com/Marcel0Borg3s/portfolio_web))
- Chat com sessão, sugestões de pergunta e citação de fontes
- Integração com a API REST

#### Infraestrutura

- Git e GitHub
- Linux
- uv (gerenciamento de dependências e ambiente)
- Configurações por variáveis de ambiente

### Arquitetura do Projeto

A aplicação segue uma arquitetura dividida entre frontend e backend:

- Backend: Django e Django REST Framework são responsáveis pela lógica de negócio, dados do perfil, integração com IA e disponibilização dos endpoints da API.
- Frontend: oferece a experiência visual, a interface de conversação e as interações com o avatar.
- Integração com IA: utiliza provedores externos de inteligência artificial para gerar respostas contextualizadas com base nas informações profissionais do desenvolvedor.

### Como Começar

Requisitos: Python 3.13 ou superior e [uv](https://docs.astral.sh/uv/).

O projeto foi criado e é gerenciado com uv: as dependências ficam declaradas em `pyproject.toml`, o ambiente virtual em `.venv` e a versão do Python em `.python-version`.

Clone o repositório:

    git clone https://github.com/Marcel0Borg3s/portfolio.ia.git
    cd portfolio.ia

Sincronize o ambiente e instale as dependências:

    uv sync

Copie o arquivo `.env.example` para `.env` e preencha com suas chaves de API e demais configurações sensíveis. O `.env` não deve ser versionado:

    cp .env.example .env

Execute as migrações do banco de dados:

    uv run python manage.py migrate

Inicie o servidor de desenvolvimento:

    uv run python manage.py runserver

Depois de cadastrar o perfil e anexar o currículo no admin, construa o índice:

    uv run python manage.py knowledge_reindex

### Produção (Docker)

O repositório traz `Dockerfile`, `deploy/gunicorn.conf.py`, `deploy/nginx.conf` e `docker-compose.yml` (MySQL, gunicorn e nginx). O frontend tem o compose próprio e os dois compartilham a rede `portfolio`.

    cp .env.production.example .env      # preencha as chaves
    docker compose up -d --build
    docker compose exec api python manage.py createsuperuser

O entrypoint aplica as migrações e junta os estáticos antes de subir o gunicorn. A API responde em `http://localhost:8080` (ajuste `WEB_PORT`). Depois de cadastrar o perfil no admin, rode a indexação dentro do container:

    docker compose exec api python manage.py knowledge_reindex

No repositório do frontend:

    docker compose up -d --build

Ele responde em `http://localhost:8081` e chama a API pelo próprio nginx, sem CORS. O checklist de segurança e os headers do proxy estão em [docs/seguranca.md](docs/seguranca.md).

### Montagem assistida por IA

O repositório traz um [AGENTS.md](AGENTS.md) com o passo a passo para um agente de código montar o projeto: dependências, variáveis de ambiente, migração, cadastro do currículo, indexação e critérios de validação.

Se você usa um assistente de IA no terminal, basta pedir:

    Leia o AGENTS.md deste repositório e monte o projeto na minha máquina seguindo o passo a passo. Me peça apenas o que eu precisar fornecer, como chaves e credenciais.

Sem chave de IA o projeto ainda sobe: o chat fica desativado e o painel avisa o motivo.

### Personalização

Este projeto foi feito para ser adaptado e reutilizado.

Você pode:

- Substituir o perfil profissional padrão pelas suas próprias informações.
- Personalizar as instruções da IA e o comportamento das respostas.
- Configurar o provedor de inteligência artificial de sua preferência.
- Modificar o frontend e os arquivos dos avatares.
- Expandir o backend com novas funcionalidades.

### Segurança

Chaves de API, credenciais e configurações sensíveis ficam em variáveis de ambiente, nunca no código.

O que já está implementado e testado:

- leitura pública, escrita só para staff; configuração de IA e histórico de conversas só para admin;
- chat com limite por minuto e por dia por IP, para proteger a chave de IA;
- reindexação fechada em produção, liberada por `KNOWLEDGE_REINDEX_TOKEN` e comparada em tempo constante;
- upload de currículo validado por extensão, tamanho e assinatura do arquivo;
- mensagens de erro do provedor sanitizadas antes de ir para o log ou para o cliente;
- com `DJANGO_DEBUG=0` o projeto recusa subir com `SECRET_KEY` fraca, exige `ALLOWED_HOSTS` e liga cookies seguros, HTTPS e `X-Frame-Options`.

O relatório completo, com os riscos aceitos e o checklist de publicação, está em
[docs/seguranca.md](docs/seguranca.md).

Nunca envie seu arquivo `.env` ou credenciais privadas de API para o repositório.

### Autor

Marcelo Borges

Desenvolvedor independente e criador deste projeto.

- GitHub: https://github.com/Marcel0Borg3s
- LinkedIn: https://www.linkedin.com/in/mborgesx/

### Licença

Este projeto está licenciado sob a licença MIT.

Você tem liberdade para utilizar, copiar, modificar, mesclar, publicar, distribuir, sublicenciar e comercializar cópias deste software, desde que mantenha os avisos de direitos autorais e a licença original.

Consulte o arquivo [LICENSE](LICENSE) para obter mais detalhes.

---

## English

A professional portfolio that works like a living CV. Instead of a static page, the recruiter finds the CV file to read and download, the profile sections organized, and an assistant that answers questions about the candidate's background, always citing where the information came from.

The idea is simple and open: whoever clones the project uploads their own CV, the AI reads the file and the registered sections, and anyone can have an AI-powered portfolio online. This repository is the backend; the frontend is a separate project, also open.

What the recruiter sees:

- the CV as PDF or DOCX, with buttons to open and download;
- profile, experience, education, skills, projects, and certifications, in the order of interest defined by the portfolio owner;
- the assistant highlighted, fixed on the side on desktop and in the bottom bar on mobile, answering only from the CV and saying so when the answer is not there.

### Main Features

- Interactive online professional portfolio.
- CV in PDF or DOCX attached to the profile, available to view and download.
- AI assistant for answering questions about professional experience and skills, always
  citing the source it used.
- Conversation continuity: the session is resumed through the `session_id`.
- Structured professional information stored in a database.
- Configurable AI instructions (system prompt).
- REST API for communication between frontend and backend.
- Assistant character with idle, thinking, and typing states.
- Configurable order of interest for experience and projects, no code changes.
- Customizable profile, projects, education, and certifications.

### CV and assistant (RAG)

The CV attached to the profile and the database sections become a single knowledge base.
The backend extracts the text, splits it into chunks, generates embeddings, and keeps the
index inside the database. Retrieval is hybrid (vector + lexical + literal phrase) and the
answer is grounded in the context: if the information is not in the CV, the assistant
refuses instead of making it up.

Main endpoints:

| Method | Route | Purpose |
|--------|-------|---------|
| GET | `/api/v1/portfolio/` | profile, sections, CV, and assistant state in one call |
| GET | `/api/v1/knowledge/status/` | index state |
| POST | `/api/v1/knowledge/chat/` | question with optional `session_id` |
| GET | `/api/v1/knowledge/chat/<session>/` | conversation history |
| POST | `/api/v1/knowledge/reindex/` | rebuild the index |
| GET | `/api/v1/profile_cv/<id>/cv/` | view the CV; `?download=1` downloads it |

Building the index:

    uv run python manage.py knowledge_reindex
    uv run python manage.py knowledge_reindex --status

The full design, decisions, and limitations are in
[docs/arquitetura-rag.md](docs/arquitetura-rag.md).

### Separate frontend project

The frontend lives in another repository and another origin. The backend already ships
what it needs to start:

- CORS allowed for the development origins (`DJANGO_CORS_ORIGINS`);
- OpenAPI contract at `/api/schema/`, Swagger at `/api/docs/`, ReDoc at `/api/redoc/`;
- `GET /api/health/` for the frontend to check connectivity;
- public read and chat, writes restricted to a staff user.

The full handoff, field by field and state by state, is in
[docs/api-frontend.md](docs/api-frontend.md).

### Technology Stack

#### Backend

- Python
- Django
- Django REST Framework
- MySQL (mysqlclient)
- PostgreSQL (planned)
- OpenAI API / DeepSeek API
- Embeddings and hybrid search for RAG (`text-embedding-3-small`)
- pypdf and python-docx (CV extraction)

#### Frontend

- React, TypeScript, and Tailwind CSS (separate project: [portfolio_web](https://github.com/Marcel0Borg3s/portfolio_web))
- Chat with session, question suggestions, and source citations
- REST API integration

#### Infrastructure

- Git and GitHub
- Linux
- uv (dependency and environment management)
- Environment-based configuration

### Project Architecture

The application follows a backend/frontend architecture:

- Backend: Django and Django REST Framework handle business logic, profile data, AI integration, and API endpoints.
- Frontend: provides the visual experience, chat interface, and avatar interactions.
- AI Integration: uses external AI providers to generate contextual responses based on the developer's professional information.

### Getting Started

Requirements: Python 3.13 or higher and [uv](https://docs.astral.sh/uv/).

The project was created with uv and is managed by it: dependencies are declared in `pyproject.toml`, the virtual environment lives in `.venv`, and the Python version is set in `.python-version`.

Clone the repository:

    git clone https://github.com/Marcel0Borg3s/portfolio.ia.git
    cd portfolio.ia

Sync the environment and install the dependencies:

    uv sync

Copy the `.env.example` file to `.env` and fill in your API keys and other sensitive settings. The `.env` file must not be committed:

    cp .env.example .env

Run database migrations:

    uv run python manage.py migrate

Start the development server:

    uv run python manage.py runserver

After registering the profile and attaching the CV in the admin, build the index:

    uv run python manage.py knowledge_reindex

### Production (Docker)

The repository ships `Dockerfile`, `deploy/gunicorn.conf.py`, `deploy/nginx.conf`, and `docker-compose.yml` (MySQL, gunicorn, and nginx). The frontend has its own compose file, and both share the `portfolio` network.

    cp .env.production.example .env      # fill in the keys
    docker compose up -d --build
    docker compose exec api python manage.py createsuperuser

The entrypoint applies migrations and collects static files before starting gunicorn. The API answers on `http://localhost:8080` (adjust `WEB_PORT`). After registering the profile in the admin, run the indexing inside the container:

    docker compose exec api python manage.py knowledge_reindex

In the frontend repository:

    docker compose up -d --build

It answers on `http://localhost:8081` and calls the API through its own nginx, so there is no CORS. The security checklist and proxy headers are in [docs/seguranca.md](docs/seguranca.md).

### AI-assisted setup

The repository ships an [AGENTS.md](AGENTS.md) with the step-by-step for a coding agent to set the project up: dependencies, environment variables, migrations, profile and CV registration, indexing, and validation criteria.

If you use an AI assistant in the terminal, just ask:

    Read the AGENTS.md in this repository and set the project up on my machine following the steps. Ask me only for what I need to provide, such as keys and credentials.

Without an AI key the project still starts: the chat is disabled and the panel explains why.

### Customization

This project is intended to be adapted and reused.

You can:

- Replace the default professional profile with your own information.
- Customize the AI instructions and response behavior.
- Configure your preferred AI provider.
- Modify the frontend and avatar assets.
- Extend the backend with additional features.

### Security

API keys, credentials, and sensitive configuration are stored in environment variables, never in code.

What is already implemented and tested:

- public reads, staff-only writes; AI configuration and conversation history restricted to admin;
- chat limited per minute and per day per IP, to protect the AI key;
- reindexing closed in production, unlocked by `KNOWLEDGE_REINDEX_TOKEN` with a constant-time comparison;
- CV upload validated by extension, size, and file signature;
- provider error messages sanitized before reaching the log or the client;
- with `DJANGO_DEBUG=0` the project refuses to start with a weak `SECRET_KEY`, requires `ALLOWED_HOSTS`, and enables secure cookies, HTTPS, and `X-Frame-Options`.

The full report, with accepted risks and the publishing checklist, is in
[docs/seguranca.md](docs/seguranca.md).

Never commit your `.env` file or private API credentials to the repository.

### Author

Marcelo Borges

Independent developer and creator of this project.

- GitHub: https://github.com/Marcel0Borg3s
- LinkedIn: https://www.linkedin.com/in/mborgesx/

### License

This project is licensed under the MIT License.

You are free to use, copy, modify, merge, publish, distribute, sublicense, and sell copies of this software, provided that the original copyright and license notice are included.

See the [LICENSE](LICENSE) file for details.

---

[Voltar ao topo](#portfólio-de-desenvolvedor-com-inteligência-artificial)
