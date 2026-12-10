"""Normalização, tokenização, chunking e casamento de expressões.

Portado do ai_integ (VectorStore/02hermes.py) sem dependência de LangChain:
mesmas regras de limpeza, stopwords e busca de frases, adaptadas a um
currículo em português.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from knowledge.services import config

_RAW_STOPWORDS = """a o as os um uma uns umas de do da dos das em no na nos nas por para com sem
    sob sobre entre que e ou se ao aos a às é são ser foi era ja já nao não mais
    menos muito pouco como qual quais quem quando onde porque pois tambem também
    mas porem porém seu sua seus suas meu minha este esta esse essa isso aquilo
    isto ele ela eles elas voce você vocês nós eu tu lhe lhes me tem ter haver
    ha há fala falar dizer""".split()


def fold_accents(text: str) -> str:
    """Minúsculas sem acento: 'competências' e 'competencias' viram o mesmo termo."""
    lowered = text.lower().replace('\u00ad', '')
    decomposed = unicodedata.normalize('NFKD', lowered)
    return ''.join(char for char in decomposed if not unicodedata.combining(char))


STOPWORDS = frozenset(fold_accents(word) for word in _RAW_STOPWORDS)


def clean_text(text: str) -> str:
    """Normaliza o texto extraído (PDFs usam TAB como separador de palavras)."""
    text = text.replace("\t", " ").replace("\u00ad", "").replace("\r\n", "\n")
    text = re.sub(r"[ ]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def tokenize(text: str) -> set[str]:
    """Termos significativos do texto, para o canal lexical."""
    words = re.findall(r"[0-9a-z]+", fold_accents(text))
    return {word for word in words if len(word) >= 3 and word not in STOPWORDS}


def normalize_for_phrase(text: str) -> str:
    """Minúsculas, hífen e pontuação viram espaço: 'pós-graduação' = 'pos graduacao'."""
    return " ".join(re.findall(r"[0-9a-z]+", fold_accents(text)))


STEM_PREFIX_LENGTH = 6


def stem(word: str) -> str:
    """Radical curto do português: 'experiencias' e 'experiencia' -> 'experi'.

    Prefixo fixo resolve plural, gênero e flexões comuns sem dependência de um
    stemmer completo. Serve só ao canal lexical; os embeddings cuidam do resto.
    """
    return word[:STEM_PREFIX_LENGTH] if len(word) > STEM_PREFIX_LENGTH else word


def stem_tokens(text: str) -> set[str]:
    """Termos do canal lexical, já reduzidos ao radical."""
    return {stem(token) for token in tokenize(text)}


def query_phrases(question: str) -> list[str]:
    """Expressões literais da pergunta, das mais longas para as mais curtas."""
    words = normalize_for_phrase(question).split()
    phrases: list[str] = []
    for size in range(config.MAX_PHRASE_WORDS, 1, -1):
        for start in range(len(words) - size + 1):
            window = words[start : start + size]
            if window[0] in STOPWORDS or window[-1] in STOPWORDS:
                continue
            if all(word in STOPWORDS for word in window):
                continue
            phrase = " ".join(window)
            if phrase not in phrases:
                phrases.append(phrase)
    return phrases


def _split_long(block: str, chunk_size: int) -> list[str]:
    """Quebra um parágrafo maior que o limite, preferindo fim de frase."""
    parts: list[str] = []
    remaining = block.strip()
    while len(remaining) > chunk_size:
        window = remaining[:chunk_size]
        cut = max(window.rfind(". "), window.rfind("! "), window.rfind("? "))
        if cut < chunk_size // 2:
            cut = window.rfind(" ")
        if cut <= 0:
            cut = chunk_size
        parts.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    if remaining:
        parts.append(remaining)
    return parts


def _overlap_tail(text: str, overlap: int) -> str:
    """Fim do chunk anterior, cortado em fronteira de palavra."""
    if overlap <= 0 or len(text) <= overlap:
        return ""
    tail = text[-overlap:]
    space = tail.find(" ")
    if space != -1:
        tail = tail[space + 1 :]
    tail = tail.strip()
    return tail if len(tail) >= overlap // 4 else ""


def split_text(
    text: str,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[str]:
    """Texto -> chunks de até `chunk_size` caracteres, com sobreposição."""
    chunk_size = chunk_size or config.CHUNK_SIZE
    overlap = config.CHUNK_OVERLAP if overlap is None else overlap

    text = clean_text(text)
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    blocks: list[str] = []
    for paragraph in paragraphs:
        blocks.extend(_split_long(paragraph, chunk_size))

    chunks: list[str] = []
    buffer = ""
    for block in blocks:
        if not buffer:
            buffer = block
            continue
        candidate = f"{buffer}\n\n{block}"
        if len(candidate) <= chunk_size:
            buffer = candidate
            continue
        chunks.append(buffer)
        tail = _overlap_tail(buffer, overlap)
        buffer = f"{tail}\n\n{block}" if tail and len(tail) + len(block) + 2 <= chunk_size else block
    if buffer:
        chunks.append(buffer)

    unique: list[str] = []
    seen: set[str] = set()
    for chunk in chunks:
        if len(chunk) < config.MIN_CHUNK_CHARS and unique:
            unique[-1] = f"{unique[-1]}\n\n{chunk}"
            continue
        if chunk in seen:
            continue
        seen.add(chunk)
        unique.append(chunk)
    return unique


def join_blocks(blocks: Iterable[str]) -> str:
    """Junta blocos não vazios em parágrafos."""
    return "\n\n".join(block.strip() for block in blocks if block and block.strip())


def first_snippet(text: str, limit: int = 240) -> str:
    """Resumo de um trecho para exibir como fonte."""
    flat = re.sub(r"\s+", " ", text).strip()
    if len(flat) <= limit:
        return flat
    cut = flat.rfind(" ", 0, limit)
    return flat[: cut if cut > 0 else limit].rstrip() + "..."
