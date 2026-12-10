# Arquitetura do conhecimento (RAG do currículo)

Este documento explica a ideia do projeto e como o backend entrega a experiência do
recrutador. O frontend ainda não existe, mas o contrato da API já foi desenhado para ele.

## A ideia

O projeto é um portfólio open source. Quem clona sobe o próprio currículo e as próprias
seções profissionais; o recrutador abre a página e tem três coisas:

1. o currículo em arquivo, para ler no navegador ou baixar;
2. as seções estruturadas do perfil (experiências, formação, competências, projetos,
   certificações);
3. um assistente que responde perguntas sobre o candidato, com citação da fonte e
   continuidade da conversa.

O assistente não é um chatbot genérico: ele responde **somente** com o que está no
currículo e no perfil. Se a informação não estiver lá, ele recusa em vez de inventar.

## O que o recrutador vê

```
+----------------------------------------------------------------------------------+
|  MARCELO BORGES                                     [Ver currículo] [Baixar]     |
|  Analista de Processos e Riscos de TI                                            |
+----------------------------------------------------------------------------------+
|  Perfil        |  Experiências   | Formação   | Competências | Projetos           |
|  (cards)       |  (cards)        | (cards)    | (chips)      | (cards)            |
+----------------------------------------------------------------------------------+
|  Pergunte sobre o candidato                                                      |
|  ------------------------------------------------------------------------------  |
|  Você:  Quais tecnologias o candidato domina?                                    |
|  Bot :  O candidato domina Python, Django, PostgreSQL, APIs REST, Docker...       |
|         (Fonte: Currículo, página 2)                                             |
|         fonte: Currículo (CV.docx)  .  Competências técnicas                     |
|  ------------------------------------------------------------------------------  |
|  [ digite sua pergunta... ]                        sessão: 3b0f... (continua)    |
+----------------------------------------------------------------------------------+
```

Tudo acima sai de **uma** chamada: `GET /api/v1/portfolio/`.

## O fluxo

```
 candidato          backend (Django)                          recrutador
    |                     |                                        |
    |  sobe o CV          |                                        |
    |-------------------->| Profile.cv_file (media/cv/)            |
    |                     |                                        |
    |  knowledge_reindex  |                                        |
    |-------------------->| 1. extrai texto (pypdf / python-docx)  |
    |                     | 2. junta as seções do banco            |
    |                     | 3. chunk 1000/200                      |
    |                     | 4. embeddings (text-embedding-3-small) |
    |                     | 5. grava Chunk + KnowledgeSource       |
    |                     |                                        |
    |                     |         GET /portfolio/                |
    |                     |<---------------------------------------|
    |                     |  perfil + seções + CV + estado         |
    |                     |--------------------------------------->|
    |                     |                                        |
    |                     |         POST /knowledge/chat/          |
    |                     |<---------------------------------------|
    |                     | 6. pergunta autônoma (histórico)       |
    |                     | 7. busca híbrida (vetor+lexical+frase) |
    |                     | 8. LLM travado no contexto             |
    |                     | 9. grava Conversation (session_id)     |
    |                     |--------------------------------------->|
```

## Camadas do app `knowledge`

| Arquivo                      | Responsabilidade                                                |
|------------------------------|-----------------------------------------------------------------|
| `services/extract.py`        | PDF/DOCX/TXT -> páginas de texto limpo                          |
| `services/documents.py`      | banco + CV -> seções (`KnowledgeSource`) com hash de conteúdo    |
| `services/text.py`           | limpeza, chunking com overlap, tokens com radical, frases       |
| `services/ai.py`             | embeddings e chat (endpoint compatível com OpenAI)              |
| `services/index.py`          | orquestra o reindex e troca o índice numa transação             |
| `services/retrieval.py`      | busca híbrida + fusão RRF                                       |
| `services/rag.py`            | conversa: histórico, reescrita da pergunta, prompt, citação     |
| `services/links.py`          | URLs de visualizar/baixar o currículo                           |

## API

| Método | Rota                                | Para que serve                                     |
|--------|-------------------------------------|----------------------------------------------------|
| GET    | `/api/v1/portfolio/`                | payload único da página do recrutador              |
| GET    | `/api/v1/knowledge/status/`         | o índice está pronto? o que entrou?                |
| GET    | `/api/v1/knowledge/sources/`        | seções indexadas com contagem de trechos           |
| POST   | `/api/v1/knowledge/reindex/`        | reconstrói o índice (header `X-Reindex-Token`)     |
| POST   | `/api/v1/knowledge/chat/`           | pergunta + `session_id` -> resposta com fontes     |
| GET    | `/api/v1/knowledge/chat/<session>/` | histórico da conversa                              |
| DELETE | `/api/v1/knowledge/chat/<session>/` | encerra a sessão                                   |
| GET    | `/api/v1/profile_cv/<id>/cv/`       | currículo inline; `?download=1` baixa              |

Exemplo de pergunta:

```
POST /api/v1/knowledge/chat/
{"question": "Quais tecnologias o candidato domina?"}

200
{
  "session_id": "3b0f2c1a-...",
  "question": "Quais tecnologias o candidato domina?",
  "answer": "O candidato domina Python, Django, PostgreSQL... (Fonte: Currículo (CV.docx))",
  "refused": false,
  "sources": [
    {"kind": "cv", "title": "Currículo (CV.docx)", "ref": "cv:1", "page": 2,
     "snippet": "...", "distance": 0.46, "coverage": 0.42}
  ],
  "history_url": "http://localhost:8000/api/v1/knowledge/chat/3b0f2c1a-.../"
}
```

A segunda pergunta manda o mesmo `session_id` e o modelo entende o encadeamento
("e a formação?"). A memória fica no banco (`Conversation`), não em RAM: o recrutador
pode fechar a aba e voltar.

## Decisões e por quê

- **Índice no banco, não no Chroma.** O `ai_integ` usa Chroma em disco porque era um
  script sobre um PDF de 400 páginas. Aqui o índice pertence a um currículo de poucas
  centenas de trechos e precisa acompanhar o banco: cada trecho é uma linha em `Chunk`,
  reconstruída numa transação. Nada de arquivo de índice dessincronizado, nada de
  serviço extra no deploy.
- **Busca híbrida herdada do `ai_integ`.** Vetor sozinho erra nome próprio, sigla e
  termo raro; o canal lexical com IDF e o casamento de expressão literal cobrem isso.
  A fusão é por Reciprocal Rank Fusion.
- **Calibração do corte vetorial.** Com `text-embedding-3-small`, perguntas cobertas
  pelo currículo ficaram entre 0,44 e 0,58 de distância de cosseno; perguntas fora do
  escopo ficaram acima de 0,72. O corte fica em **0,66** (`KNOWLEDGE_MAX_DISTANCE`).
- **Acento e plural não podem derrubar a busca.** `tokenize` ignora acento e o canal
  lexical compara radicais de 6 letras: "experiencias" encontra "experiência".
- **Prompt configurável com regra fixa.** O `AIConfiguration` do admin define persona,
  instruções, temperatura e modelo; as regras de fundamentação (responder só pelo
  contexto, citar fonte, recusar quando não houver) são anexadas sempre.
- **Reindexação explícita.** Indexar custa chamada de API. O índice só é reconstruído
  quando o comando ou o endpoint roda, e a execução reaproveita o resultado anterior se
  nada mudou (assinatura por hash do conteúdo + parâmetros + modelo).
- **Modo offline.** `KNOWLEDGE_FAKE_AI=1` troca embeddings e LLM por versões
  determinísticas: a suíte roda sem rede e sem chave.

## Como rodar

```
uv sync
uv run python manage.py migrate

# 1) cadastre o perfil (com o currículo anexado) no admin: /admin/
# 2) construa o índice
uv run python manage.py knowledge_reindex
uv run python manage.py knowledge_reindex --status

# 3) abra a API
uv run python manage.py runserver
curl http://localhost:8000/api/v1/portfolio/
```

Testes:

```
uv run python manage.py test knowledge --settings=core.test_settings
KNOWLEDGE_LIVE_TEST=1 uv run python manage.py test knowledge.tests.LiveRagTests \
    --settings=core.test_settings -v 2
```

## Limitações conhecidas

- Sem autenticação: o chat é público (protegido por limite de requisições por IP) e a
  reindexação deve usar `KNOWLEDGE_REINDEX_TOKEN` em produção.
- Um candidato por instância (o primeiro `Profile`). Multi-perfil exigiria escopo por
  usuário em todos os modelos.
- A reindexação é síncrona; com muitos documentos vale mover para uma task.
- Sem OCR: PDF escaneado sem camada de texto é rejeitado com aviso claro.
