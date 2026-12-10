# Portfólio de Desenvolvedor com Inteligência Artificial

[Português](#português) | [English](#english)

---

## Português

Um portfólio pessoal open source, integrado com inteligência artificial, que vai além de um currículo online tradicional.

O projeto oferece um perfil profissional interativo, no qual visitantes podem fazer perguntas sobre a trajetória, experiências, habilidades técnicas, formação acadêmica e projetos do desenvolvedor por meio de um assistente com IA.

### Sobre o Projeto

O objetivo é construir um currículo digital dinâmico, com um assistente de inteligência artificial integrado, capaz de responder a perguntas profissionais com base em informações estruturadas do perfil e instruções previamente configuradas.

O projeto foi pensado para ser reutilizável: qualquer pessoa pode clonar o repositório, personalizar suas próprias informações, configurar seu provedor de IA e publicar seu próprio portfólio inteligente.

### Principais Funcionalidades

- Portfólio profissional online e interativo.
- Currículo em PDF ou DOCX anexado ao perfil, disponível para visualizar e baixar.
- Assistente de IA para responder perguntas sobre experiências profissionais e habilidades,
  sempre com citação da fonte consultada.
- Conversa com continuidade: a sessão é retomada pelo `session_id`.
- Informações profissionais estruturadas e armazenadas em banco de dados.
- Instruções de IA configuráveis (system prompt).
- API REST para comunicação entre frontend e backend.
- Estados interativos do avatar (ocioso, pensando, escrevendo e falando).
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

- HTML, CSS e JavaScript
- Interface com avatar interativo
- Integração com API REST

#### Infraestrutura

- Git e GitHub
- Docker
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

### Personalização

Este projeto foi feito para ser adaptado e reutilizado.

Você pode:

- Substituir o perfil profissional padrão pelas suas próprias informações.
- Personalizar as instruções da IA e o comportamento das respostas.
- Configurar o provedor de inteligência artificial de sua preferência.
- Modificar o frontend e os arquivos dos avatares.
- Expandir o backend com novas funcionalidades.

### Segurança

Chaves de API, credenciais e configurações sensíveis devem ser armazenadas em variáveis de ambiente.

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

An open source personal portfolio, integrated with artificial intelligence, that goes beyond a traditional online CV.

The project provides an interactive professional profile where visitors can ask questions about the developer's background, experience, technical skills, education, and projects through an AI-powered assistant.

### About the Project

The goal is to build a dynamic digital CV with an integrated AI assistant capable of answering professional questions based on structured profile information and predefined instructions.

The project is designed to be reusable: anyone can clone the repository, customize the information, configure their own AI provider, and deploy their own intelligent portfolio.

### Main Features

- Interactive online professional portfolio.
- CV in PDF or DOCX attached to the profile, available to view and download.
- AI assistant for answering questions about professional experience and skills, always
  citing the source it used.
- Conversation continuity: the session is resumed through the `session_id`.
- Structured professional information stored in a database.
- Configurable AI instructions (system prompt).
- REST API for communication between frontend and backend.
- Interactive avatar states (idle, thinking, typing, speaking).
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

- HTML, CSS and JavaScript
- Interactive avatar interface
- REST API integration

#### Infrastructure

- Git and GitHub
- Docker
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

### Customization

This project is intended to be adapted and reused.

You can:

- Replace the default professional profile with your own information.
- Customize the AI instructions and response behavior.
- Configure your preferred AI provider.
- Modify the frontend and avatar assets.
- Extend the backend with additional features.

### Security

API keys, credentials, and sensitive configuration must be stored in environment variables.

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
