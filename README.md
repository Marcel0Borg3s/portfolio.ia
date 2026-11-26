# AI-Powered Developer Portfolio

**Selecione seu idioma / Select your language:**

🇧🇷 [Português](#português) | 🇺🇸 [English](#english)

---

# Português

Bem-vindo ao AI-Powered Developer Portfolio!

Um currículo profissional inteligente, integrado com IA,
desenvolvido com Django e Django REST Framework.

[Voltar ao topo](#ai-powered-developer-portfolio)

# Portfólio de Desenvolvedor com Inteligência Artificial

Um portfólio pessoal open source, integrado com inteligência artificial, que vai além de um currículo online tradicional.

O projeto oferece um perfil profissional interativo, no qual visitantes podem fazer perguntas sobre a trajetória, experiências, habilidades técnicas, formação acadêmica e projetos do desenvolvedor por meio de um assistente com IA.

## Sobre o Projeto

O objetivo é construir um currículo digital dinâmico, com um assistente de inteligência artificial integrado, capaz de responder a perguntas profissionais com base em informações estruturadas do perfil e instruções previamente configuradas.

O projeto foi desenvolvido com a proposta de ser reutilizável: qualquer pessoa pode clonar o repositório, personalizar suas próprias informações, configurar seu provedor de IA e publicar seu próprio portfólio inteligente.

## Principais Funcionalidades

- Portfólio profissional online e interativo.
- Assistente de IA para responder perguntas sobre experiências profissionais e habilidades.
- Informações profissionais estruturadas e armazenadas em banco de dados.
- Instruções de IA configuráveis (system prompt).
- API REST para comunicação entre frontend e backend.
- Estados interativos do avatar (ocioso, pensando, escrevendo e falando).
- Perfil, projetos, formação acadêmica e certificações personalizáveis.

## Tecnologias Utilizadas

### Backend

- Python
- Django
- Django REST Framework
- PostgreSQL (planejado)
- OpenAI API / DeepSeek API

### Frontend

- HTML, CSS e JavaScript
- Interface com avatar interativo
- Integração com API REST

### Infraestrutura

- Git e GitHub
- Docker
- Linux
- Configurações por variáveis de ambiente

## Arquitetura do Projeto

A aplicação segue uma arquitetura dividida entre frontend e backend:

- **Backend:** Django e Django REST Framework são responsáveis pela lógica de negócio, dados do perfil, integração com IA e disponibilização dos endpoints da API.
- **Frontend:** oferece a experiência visual, a interface de conversação e as interações com o avatar.
- **Integração com IA:** utiliza provedores externos de inteligência artificial para gerar respostas contextualizadas com base nas informações profissionais do desenvolvedor.

## Como Começar

Clone o repositório:

```bash
git clone https://github.com/YOUR_USERNAME/ai-developer-portfolio.git
cd ai-developer-portfolio
```

Crie e ative um ambiente virtual:

```bash
python -m venv venv
source venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Configure suas variáveis de ambiente utilizando o arquivo `.env.example` disponibilizado no projeto.

Execute as migrações do banco de dados:

```bash
python manage.py migrate
```

Inicie o servidor de desenvolvimento:

```bash
python manage.py runserver
```

## Personalização

Este projeto foi desenvolvido para permitir adaptações e reutilização.

Você pode:

- Substituir o perfil profissional padrão pelas suas próprias informações.
- Personalizar as instruções da IA e o comportamento das respostas.
- Configurar o provedor de inteligência artificial de sua preferência.
- Modificar o frontend e os arquivos dos avatares.
- Expandir o backend com novas funcionalidades.

## Segurança

Chaves de API, credenciais e configurações sensíveis devem ser armazenadas em variáveis de ambiente.

Nunca envie seu arquivo `.env` ou credenciais privadas de API para o repositório.

## Autor

**Marcelo Borges**

Desenvolvedor independente e criador deste projeto.

- GitHub: [https://github.com/YOUR_USERNAME](https://github.com/YOUR_USERNAME)
- LinkedIn: [https://www.linkedin.com/in/mborgesx/](https://www.linkedin.com/in/mborgesx/)

## Licença

Este projeto está licenciado sob a licença MIT.

Você tem liberdade para utilizar, copiar, modificar, mesclar, publicar, distribuir, sublicenciar e comercializar cópias deste software, desde que mantenha os avisos de direitos autorais e a licença original.

Consulte o arquivo [LICENSE](LICENSE) para obter mais detalhes.

---

*Desenvolvido com Python, Django e Inteligência Artificial. Open source e livre para adaptação.*
---

# English

Welcome to AI-Powered Developer Portfolio!

An intelligent professional CV integrated with AI,
built with Django and Django REST Framework.

[Back to top](#ai-powered-developer-portfolio)

# AI-Powered Developer Portfolio

An open-source, AI-powered personal portfolio that goes beyond a traditional online CV.

The project provides an interactive professional profile where visitors can ask questions about the developer's background, experience, technical skills, education, and projects through an AI-powered assistant.

## About the Project

The goal is to build a dynamic digital CV with an integrated AI assistant capable of answering professional questions based on structured profile information and predefined instructions.

The project is designed to be reusable: anyone can clone the repository, customize the information, configure their own AI provider, and deploy their own intelligent portfolio.

## Main Features

- Interactive online professional portfolio.
- AI assistant for answering questions about professional experience and skills.
- Structured professional information stored in a database.
- Configurable AI instructions (system prompt).
- REST API for communication between frontend and backend.
- Interactive avatar states (idle, thinking, typing, speaking).
- Customizable profile, projects, education, and certifications.

## Technology Stack

### Backend
- Python
- Django
- Django REST Framework
- PostgreSQL (planned)
- OpenAI API / DeepSeek API

### Frontend
- HTML, CSS and JavaScript
- Interactive avatar interface
- REST API integration

### Infrastructure
- Git and GitHub
- Docker
- Linux
- Environment-based configuration

## Project Architecture

The application follows a backend/frontend architecture:

- **Backend:** Django and Django REST Framework handle business logic, profile data, AI integration, and API endpoints.
- **Frontend:** Provides the visual experience, chat interface, and avatar interactions.
- **AI Integration:** Uses external AI providers to generate contextual responses based on the developer's professional information.

## Getting Started

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/ai-developer-portfolio.git
cd ai-developer-portfolio
```

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure your environment variables using the provided `.env.example` file.

Run database migrations:

```bash
python manage.py migrate
```

Start the development server:

```bash
python manage.py runserver
```

## Customization

This project is intended to be adapted and reused.

You can:
- Replace the default professional profile with your own information.
- Customize the AI instructions and response behavior.
- Configure your preferred AI provider.
- Modify the frontend and avatar assets.
- Extend the backend with additional features.

## Security

API keys, credentials, and sensitive configuration must be stored in environment variables.

Never commit your `.env` file or private API credentials to the repository.

## Author

**Marcelo Borges**

Independent developer and creator of this project.

- GitHub: https://github.com/YOUR_USERNAME
- LinkedIn: https://www.linkedin.com/in/mborgesx/

## License

This project is licensed under the MIT License.

You are free to use, copy, modify, merge, publish, distribute, sublicense, and sell copies of this software, provided that the original copyright and license notice are included.

See the [LICENSE](LICENSE) file for details.

---
[Back to top](#ai-powered-developer-portfolio)

*Built with Python, Django, and AI. Open source and free to adapt.*
