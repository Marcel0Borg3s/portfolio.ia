# Revisão de segurança e de código

Registro do review feito no backend e no frontend, do que foi corrigido e do que segue
como decisão consciente. Serve para quem for publicar o projeto e para a próxima revisão.

Data da revisão: dezembro de 2026.

## Ferramentas usadas

- `uv run python manage.py check --deploy`
- `pip-audit` (dependências Python)
- `npm audit` (dependências do frontend)
- inspeção manual do código de permissões, throttling, upload, RAG e configuração
- testes automatizados de segurança em `knowledge/tests.py` (`SecurityTests`)

## Bloqueadores corrigidos

| # | Problema | Onde estava | Correção |
|---|----------|-------------|----------|
| 1 | `POST /knowledge/reindex/` aberto quando o token não estava configurado. Qualquer pessoa disparava embeddings e gastava a chave de IA. | `knowledge/views.py` | Sem token, a rota só abre com `DEBUG=1`. Em produção fica fechada. Com token, exige o header e compara em tempo constante (`hmac.compare_digest`). |
| 2 | `SECRET_KEY` com prefixo `django-insecure-`, herdada do `startproject`. | `.env` / `core/settings.py` | Chave nova de 64 caracteres e guarda de inicialização: com `DJANGO_DEBUG=0` o projeto recusa subir com chave fraca. |
| 3 | Chat sem teto diário: 30/min por IP ainda permite dezenas de milhares de perguntas por dia, cada uma com custo de API. | `knowledge/views.py`, `core/settings.py` | Novo throttle `knowledge-chat-day` (padrão 150 por dia por IP), somado ao limite por minuto. |
| 4 | Limite de requisições em `LocMemCache`, ou seja, por processo. Com vários workers, o limite multiplica. | `core/settings.py` | Cache configurável por `REDIS_URL`; sem Redis, o comportamento é por processo e está documentado. |
| 5 | Erros do provedor de IA voltavam ao cliente e ao log com a mensagem crua, que às vezes ecoa a chave. | `knowledge/views.py` | `_safe_error` remove padrões `sk-`, `gho_`, `Bearer` e limita o tamanho; em produção o cliente recebe mensagem genérica. |
| 6 | Upload do currículo validava só a extensão: um `.pdf` com HTML era aceito e servido. | `profile_cv/validators.py` | Validação por assinatura do arquivo (`%PDF`, zip do DOCX, texto sem bytes nulos), aplicada no serializer e no modelo. |
| 7 | HSTS e backend de email presos em valores de desenvolvimento; `check --deploy` acusava 8 problemas. | `core/settings.py` | `DJANGO_HSTS_SECONDS` e `EMAIL_BACKEND` por ambiente; restou apenas o aviso de preload, que é opcional e irreversível. |
| 8 | Histórico de sessão e download do currículo sem limite de requisições. | `knowledge/views.py`, `profile_cv/views.py` | Ambos usam o throttle de leitura (120/min). |

## Mitigação adicional

- O prompt do assistente agora declara que o CONTEXTO é material de consulta, nunca
  instrução, reduzindo injeção de prompt pelo texto do currículo.
- `X-Frame-Options: DENY` em produção, cookies `Secure`, redirect para HTTPS e
  `SECURE_PROXY_SSL_HEADER` para o proxy.
- Leitura e chat públicos; escrita restrita a staff; `conversation` e `aiconfiguration`
  exigem admin até na leitura.

## Riscos aceitos, com justificativa

| Risco | Por que segue assim |
|-------|---------------------|
| Chat público, sem login | É o produto. O custo é controlado por limite por minuto e por dia, e a chave nunca vai para o front. |
| Injeção de prompt pelo CV | O conteúdo é do próprio dono do portfólio. A instrução no prompt reduz o risco; bloquear de verdade exigiria moderação de conteúdo, fora do escopo. |
| `/api/docs/` e `/api/schema/` públicos | Servem ao projeto de frontend e não expõem segredo. |
| Sem antivírus no upload | O arquivo é servido para leitura e passado por parser; a assinatura é validada e o tamanho limitado. |
| Sem CSP no front | Cabe ao servidor estático (nginx) enviar `Content-Security-Policy`, `X-Content-Type-Options` e `Referrer-Policy`. |
| Mídia em produção | O Django não serve `/media` com `DEBUG=0` (404). O nginx deve servir com `X-Content-Type-Options: nosniff` e `Content-Disposition`. |
| HSTS desligado por padrão | É irreversível na prática. Ligue só com o domínio 100% em HTTPS. |

## Checklist antes de publicar

- [ ] `DJANGO_DEBUG=0`
- [ ] `DJANGO_SECRET_KEY` longa e aleatória (o projeto recusa subir sem)
- [ ] `DJANGO_ALLOWED_HOSTS` com o domínio real
- [ ] `DJANGO_CORS_ORIGINS` só com a origem do frontend
- [ ] `KNOWLEDGE_REINDEX_TOKEN` definido
- [ ] `REDIS_URL` se houver mais de um worker
- [ ] `DJANGO_HSTS_SECONDS` depois do HTTPS confirmado
- [ ] `EMAIL_BACKEND` de SMTP, se houver email
- [ ] `/media` servido pelo nginx, sem listagem de diretório
- [ ] `manage.py check --deploy` sem erro
- [ ] `pip-audit` e `npm audit` limpos

## Como reproduzir

```
cd ~/projects/HAVYA/portf_mb
uv run python manage.py check --deploy
uv run --with pip-audit pip-audit
uv run python manage.py test --settings=core.test_settings

cd ~/projects/HAVYA/portfolio_web
npm audit
```

Prova rápida do bloqueador 1, em modo produção:

```
DJANGO_DEBUG=0 DJANGO_ALLOWED_HOSTS=127.0.0.1 DJANGO_SSL_REDIRECT=0 \
  uv run python manage.py runserver 127.0.0.1:8011 --noreload

curl -X POST -d '{}' -H 'Content-Type: application/json' \
  http://127.0.0.1:8011/api/v1/knowledge/reindex/   # 403
```
