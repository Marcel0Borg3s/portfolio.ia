"""Parâmetros do pipeline de conhecimento.

Todos os valores podem ser ajustados por variável de ambiente, para que o
projeto continue reutilizável por quem clonar o repositório.
"""

from __future__ import annotations

import os

# Chunking
CHUNK_SIZE = int(os.getenv("KNOWLEDGE_CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("KNOWLEDGE_CHUNK_OVERLAP", "200"))
MIN_CHUNK_CHARS = int(os.getenv("KNOWLEDGE_MIN_CHUNK_CHARS", "80"))

# Busca híbrida
TOP_K = int(os.getenv("KNOWLEDGE_TOP_K", "6"))
CANDIDATE_K = int(os.getenv("KNOWLEDGE_CANDIDATE_K", "20"))
LEXICAL_K = int(os.getenv("KNOWLEDGE_LEXICAL_K", "8"))
LEXICAL_MIN_COVERAGE = float(os.getenv("KNOWLEDGE_LEXICAL_MIN_COVERAGE", "0.5"))
RRF_K = int(os.getenv("KNOWLEDGE_RRF_K", "60"))
MAX_PHRASE_WORDS = int(os.getenv("KNOWLEDGE_MAX_PHRASE_WORDS", "4"))

# Distância de cosseno máxima aceita (menor = mais parecido).
# Calibrado com text-embedding-3-small e perguntas em português: perguntas
# cobertas pelo currículo ficam entre 0,44 e 0,58; perguntas fora do escopo
# ficam acima de 0,72. O corte em 0,66 separa os dois grupos com folga.
MAX_DISTANCE = float(os.getenv("KNOWLEDGE_MAX_DISTANCE", "0.66"))

# Memória da conversa (recuperada do banco a cada pergunta)
MAX_HISTORY_TURNS = int(os.getenv("KNOWLEDGE_MAX_HISTORY_TURNS", "6"))
MAX_HISTORY_CHARS = int(os.getenv("KNOWLEDGE_MAX_HISTORY_CHARS", "4000"))

# Embeddings
EMBED_BATCH = int(os.getenv("KNOWLEDGE_EMBED_BATCH", "64"))
MAX_INDEX_CHUNKS = int(os.getenv("KNOWLEDGE_MAX_INDEX_CHUNKS", "2000"))
FAKE_AI_DIM = int(os.getenv("KNOWLEDGE_FAKE_AI_DIM", "256"))

# Conteúdo aceito como currículo
CV_SUFFIXES = (".pdf", ".docx", ".txt", ".md")
CV_MAX_BYTES = int(os.getenv("KNOWLEDGE_CV_MAX_BYTES", str(10 * 1024 * 1024)))

# Limites de extração (defesa contra arquivo hostil: PDF gigante ou DOCX que é zip bomb)
MAX_CV_PAGES = int(os.getenv("KNOWLEDGE_MAX_CV_PAGES", "200"))
MAX_CV_PAGE_CHARS = int(os.getenv("KNOWLEDGE_MAX_CV_PAGE_CHARS", "200000"))
MAX_CV_TOTAL_CHARS = int(os.getenv("KNOWLEDGE_MAX_CV_TOTAL_CHARS", "2000000"))
MAX_DOCX_UNCOMPRESSED = int(os.getenv("KNOWLEDGE_MAX_DOCX_UNCOMPRESSED", str(100 * 1024 * 1024)))
MAX_DOCX_ENTRY_UNCOMPRESSED = int(
    os.getenv("KNOWLEDGE_MAX_DOCX_ENTRY_UNCOMPRESSED", str(50 * 1024 * 1024))
)

