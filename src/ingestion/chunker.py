"""
Parent-Child chunking for aeronautical ANAC documents.

Strategy:
  - Split pages into PARENT chunks (≈1250 tokens) respecting paragraph boundaries.
    Parents are stored as metadata so the agent receives full context.
  - Each parent is further split into CHILD chunks (≈300 tokens) with overlap.
    Children are the unit that gets embedded for similarity search.
  - Cross-references (e.g. "vide subseção 4.2 do RBAC 61") are preserved intact
    inside parents, so the LLM receives the surrounding context when a child is hit.
"""
import re
import uuid
from collections.abc import Generator

from src.config import CHILD_CHUNK_CHARS, CHILD_OVERLAP_CHARS, PARENT_CHUNK_CHARS


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def iter_chunks(
    page_content: str,
    document: str,
    page: int,
    section: str,
    collection_name: str,
) -> Generator[dict, None, None]:
    """
    Yield chunk dicts ready for ChromaDB insertion.

    Each dict contains:
        id          : unique string ID
        child_text  : small text used for embedding
        parent_text : full-context text returned to the LLM
        metadata    : dict with source provenance
    """
    text = _clean(page_content)
    if not text:
        return

    for parent_idx, parent_text in enumerate(_build_parents(text)):
        parent_id = f"{collection_name}_p{page}_{parent_idx}"

        for child_idx, child_text in enumerate(_build_children(parent_text)):
            yield {
                "id": f"{parent_id}_c{child_idx}_{uuid.uuid4().hex[:6]}",
                "child_text": child_text,
                "parent_text": parent_text,
                "metadata": {
                    "document": document,
                    "page": page,
                    "section": section,
                    "collection": collection_name,
                    "parent_id": parent_id,
                    # parent_text stored in metadata so retrieval can deliver
                    # full context without a second DB round-trip
                    "parent_text": parent_text,
                },
            }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _clean(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _build_parents(text: str) -> list[str]:
    """Group paragraphs into parent chunks without exceeding PARENT_CHUNK_CHARS."""
    paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
    # Very short fragments (page numbers, headers) are merged with the next paragraph
    paragraphs = _merge_short(paragraphs, min_len=40)

    parents: list[str] = []
    current: list[str] = []
    current_len = 0

    for para in paragraphs:
        if current_len + len(para) > PARENT_CHUNK_CHARS and current:
            parents.append("\n\n".join(current))
            current, current_len = [], 0
        current.append(para)
        current_len += len(para)

    if current:
        parents.append("\n\n".join(current))

    return parents


def _merge_short(paragraphs: list[str], min_len: int) -> list[str]:
    merged: list[str] = []
    for para in paragraphs:
        if merged and len(merged[-1]) < min_len:
            merged[-1] = merged[-1] + " " + para
        else:
            merged.append(para)
    return merged


def _build_children(parent_text: str) -> list[str]:
    """Split a parent chunk into overlapping child chunks using sentence boundaries."""
    sentences = _split_sentences(parent_text)
    if not sentences:
        return [parent_text[:CHILD_CHUNK_CHARS]]

    children: list[str] = []
    window: list[str] = []
    window_len = 0

    for sent in sentences:
        if window_len + len(sent) > CHILD_CHUNK_CHARS and window:
            children.append(" ".join(window))
            # Keep tail of current window as overlap for the next child
            window, window_len = _trim_to_overlap(window), 0
            window_len = sum(len(s) for s in window)

        window.append(sent)
        window_len += len(sent)

    if window:
        children.append(" ".join(window))

    return children or [parent_text[:CHILD_CHUNK_CHARS]]


def _split_sentences(text: str) -> list[str]:
    # Split on . ! ? followed by whitespace + uppercase/digit (handles "RBAC 61." etc.)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÎÔÛÀÈÌÒÙÃÕÇ0-9\"])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _trim_to_overlap(sentences: list[str]) -> list[str]:
    """Return the tail of `sentences` whose total length ≤ CHILD_OVERLAP_CHARS."""
    result: list[str] = []
    total = 0
    for sent in reversed(sentences):
        if total + len(sent) > CHILD_OVERLAP_CHARS:
            break
        result.insert(0, sent)
        total += len(sent)
    return result
