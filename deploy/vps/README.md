# Publicação em havya.systems/portfolio_mb

Stack Swarm `portifolio` rodando ao lado do site institucional e do Control, no mesmo
Traefik (entrypoint `websecure`, certresolver `cloudflare`) e na rede `traefik_public`.

## Como está montado

- `db`: MySQL 8.4, só na rede interna, volume `portifolio_db_data`.
- `api`: gunicorn na 8010, `URL_PREFIX=portfolio_mb`, sem porta publicada.
- `web`: nginx servindo o SPA e fazendo proxy de `/portfolio_mb/api`, `/admin`,
  `/static` e `/media` para a `api`. É o único serviço exposto, via Traefik.
- Segredos no Swarm: `portifolio_db_password`, `portifolio_db_root_password`,
  `portifolio_django_secret_key`, `portifolio_ai_api_key`, `portifolio_reindex_token`.
  O projeto lê `/run/secrets/<nome>` antes de olhar o ambiente.

O prefixo é único e aparece em tudo (URLs do Django, admin, links do CV), então não há
reescrita de caminho no Traefik.

## Primeira publicação

Na VPS, dentro do clone do backend:

    openssl rand -hex 24 | docker secret create portifolio_db_password -
    openssl rand -hex 24 | docker secret create portifolio_db_root_password -
    openssl rand -hex 48 | docker secret create portifolio_django_secret_key -
    openssl rand -hex 24 | docker secret create portifolio_reindex_token -
    # a chave de IA vem do .env local, sem passar por arquivo:
    sed -n 's/^AI_API_KEY=//p' .env | docker secret create portifolio_ai_api_key -

Imagens (build local na VPS, sem registry):

    docker build -t portfolio-api:latest .
    docker build -t portfolio-web:latest \
      --build-arg VITE_BASE=/portfolio_mb/ --build-arg VITE_API_URL=/portfolio_mb \
      ../portfolio_web

Subir:

    docker stack deploy -c deploy/vps/stack.yml portifolio

Primeiro acesso e conteúdo:

    C=$(docker ps -qf name=portifolio_api)
    docker exec -it $C python manage.py changepassword marcelob
    docker exec $C python manage.py knowledge_reindex

## Atualizar

    git pull
    docker build -t portfolio-api:latest .
    docker build -t portfolio-web:latest \
      --build-arg VITE_BASE=/portfolio_mb/ --build-arg VITE_API_URL=/portfolio_mb \
      ../portfolio_web
    docker service update --force --image portfolio-api:latest portifolio_api
    docker service update --force --image portfolio-web:latest portifolio_web

Trocar conteúdo, prompt ou currículo exige `knowledge_reindex` (consome embeddings).

## Currículo em PDF

O PDF do currículo é derivado do DOCX e a imagem do container não tem LibreOffice, de
propósito: instalar o pacote inteiro só para converter um arquivo não paga o tamanho da
imagem. Gere no host e leve o arquivo para o volume:

    env -u PYTHONPATH uv run python manage.py build_cv_pdf     # no host, com o DOCX atual
    C=$(docker ps -qf name=portifolio_api)
    docker cp media/cv/CV.pdf $C:/app/media/cv/CV.pdf
    docker exec $C python manage.py shell -c "
from profile_cv.models import Profile
p = Profile.objects.first(); p.cv_pdf.name = 'cv/CV.pdf'; p.save(update_fields=['cv_pdf'])
from knowledge.services.links import cv_links
print(cv_links(None, p))"

A API passa a devolver `formats: ["pdf", "docx"]` e o botão "Ver currículo" abre o PDF.
Conferir: `curl -sI .../api/v1/profile_cv/<id>/cv/pdf/` precisa responder
`Content-Type: application/pdf` e `Content-Disposition: inline`.

## Conferir

    curl -s -o /dev/null -w '%{http_code}\n' https://havya.systems/portfolio_mb/
    curl -s https://havya.systems/portfolio_mb/api/v1/knowledge/status/
    curl -s -o /dev/null -w '%{http_code}\n' https://havya.systems/portfolio_mb/admin/login/

O resto do site não pode ser afetado: `https://havya.systems/` e
`https://havya.systems/control/health/` seguem respondendo 200.

## Armadilhas já resolvidas

- `deploy.healthcheck` não é aceito no stack file; o healthcheck fica no nível do serviço.
- Atrás do Traefik o Django via `http` e redirecionava em loop: o nginx do `web`
  repassa `X-Forwarded-Proto` real (map `$http_x_forwarded_proto`).
- A sonda de saúde fala HTTP com o gunicorn: `SECURE_REDIRECT_EXEMPT` cobre
  `/api/health/`, comparado sem a barra inicial.
- `/admin` precisa de `location` próprio no nginx do front, senão cai no SPA.
