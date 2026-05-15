"""
ChromaDB RAG tool factory.

Each domain agent gets a dedicated search function that:
  1. Embeds the query with task_type=RETRIEVAL_QUERY for best retrieval accuracy.
  2. Runs cosine-similarity search against its exclusive collection.
  3. Deduplicates by parent chunk and returns parent text (full context).

The custom GeminiEmbeddingFunction uses google-genai directly to avoid
depending on the deprecated google-generativeai package.
"""
from __future__ import annotations

import logging
import time
from functools import lru_cache
from typing import Callable

import chromadb
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from src.config import (
    CHROMA_DIR,
    EMBEDDING_MODEL,
    GOOGLE_API_KEY,
    TOP_K_RETRIEVAL,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Custom embedding function (document-side: RETRIEVAL_DOCUMENT)
# ---------------------------------------------------------------------------

class _GeminiDocEmbedder(chromadb.EmbeddingFunction):
    """Embedding function used at ingestion time (RETRIEVAL_DOCUMENT task type).

    Embeds one text at a time with a rate-limit delay and exponential-backoff
    retry on 429 errors (free tier: 100 req/min for gemini-embedding-001).
    """

    _MIN_INTERVAL = 0.65   # 100 RPM → 0.6 s/req; 0.65 gives a small safety margin
    _MAX_RETRIES = 5

    def __init__(self, api_key: str, model_name: str) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model_name
        self._last_call: float = 0.0

    def _embed_one(self, text: str) -> list[float]:
        for attempt in range(self._MAX_RETRIES):
            elapsed = time.monotonic() - self._last_call
            if elapsed < self._MIN_INTERVAL:
                time.sleep(self._MIN_INTERVAL - elapsed)
            try:
                resp = self._client.models.embed_content(
                    model=self._model,
                    contents=text,
                    config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
                )
                self._last_call = time.monotonic()
                return resp.embeddings[0].values
            except ClientError as exc:
                if exc.code != 429 or attempt == self._MAX_RETRIES - 1:
                    raise
                wait = 20 * (2 ** attempt)
                logger.warning("Rate-limited (429). Aguardando %ds...", wait)
                time.sleep(wait)
        raise RuntimeError("Max retries exceeded for embedding.")  # unreachable

    def __call__(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]


# ---------------------------------------------------------------------------
# Singletons
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _chroma_client() -> chromadb.PersistentClient:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_DIR))


@lru_cache(maxsize=1)
def _embedder() -> _GeminiDocEmbedder:
    return _GeminiDocEmbedder(api_key=GOOGLE_API_KEY, model_name=EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def _genai_client() -> genai.Client:
    return genai.Client(api_key=GOOGLE_API_KEY)


# ---------------------------------------------------------------------------
# Query embedding (RETRIEVAL_QUERY — different task type for better accuracy)
# ---------------------------------------------------------------------------

def _embed_query(query: str) -> list[float]:
    resp = _genai_client().models.embed_content(
        model=EMBEDDING_MODEL,
        contents=query,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
    )
    return resp.embeddings[0].values


# ---------------------------------------------------------------------------
# Core search
# ---------------------------------------------------------------------------

def _format_hit(doc: str, meta: dict, dist: float) -> str:
    context = meta.get("parent_text", doc)
    relevance = round((1.0 - dist) * 100, 1)
    return (
        f"[Fonte] Documento: {meta.get('document', '?')} | "
        f"Página: {meta.get('page', '?')} | "
        f"Seção: {meta.get('section', '?')} | "
        f"Relevância: {relevance}%\n\n"
        f"{context}"
    )


def _search(collection_name: str, query: str, n: int = TOP_K_RETRIEVAL) -> str:
    try:
        col = _chroma_client().get_collection(
            name=collection_name,
            embedding_function=_embedder(),
        )
    except ValueError:
        return (
            f"A coleção '{collection_name}' ainda não foi indexada. "
            "Execute `python scripts/ingest.py` primeiro."
        )

    if col.count() == 0:
        return f"A coleção '{collection_name}' está vazia. Execute a ingestão primeiro."

    results = col.query(
        query_embeddings=[_embed_query(query)],
        n_results=min(n, col.count()),
        include=["documents", "metadatas", "distances"],
    )

    docs, metas, dists = (
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    )

    if not docs:
        return "Nenhum resultado relevante encontrado na base de conhecimento."

    parts: list[str] = []
    seen_parents: set[str] = set()
    for doc, meta, dist in zip(docs, metas, dists):
        pid = meta.get("parent_id", "")
        if pid in seen_parents:
            continue
        seen_parents.add(pid)
        parts.append(_format_hit(doc, meta, dist))

    return "\n\n---\n\n".join(parts)


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def create_rag_tool(collection_name: str, domain_name: str) -> Callable:
    """
    Return a typed Python function that ADK will register as a FunctionTool.

    The function queries the ChromaDB collection for `collection_name`
    and returns structured results for the domain agent to reason over.
    """

    def search_knowledge(query: str) -> dict:
        results = _search(collection_name, query)
        return {
            "domain": domain_name,
            "results": results,
        }

    search_knowledge.__name__ = f"buscar_{collection_name}"
    search_knowledge.__qualname__ = f"buscar_{collection_name}"
    search_knowledge.__doc__ = (
        f"Busca informações técnicas sobre {domain_name} nos documentos oficiais da ANAC.\n\n"
        f"Use esta ferramenta SEMPRE que precisar responder perguntas sobre {domain_name}.\n\n"
        "Args:\n"
        "    query: Pergunta ou tópico técnico em português a ser pesquisado.\n"
        "           Inclua termos técnicos específicos para melhor precisão.\n\n"
        "Returns:\n"
        "    Dicionário com trechos relevantes dos documentos, incluindo documento,\n"
        "    página e seção de cada fonte."
    )

    return search_knowledge
