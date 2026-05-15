"""
Ingestion pipeline: PDF → ChromaDB

Run once (or re-run with --force to rebuild) before starting the agent.

Usage:
    python scripts/ingest.py                 # full ingestion with image captioning
    python scripts/ingest.py --no-images     # skip image captioning (much faster, ~5 min)
    python scripts/ingest.py --domain aerodinamica_voo   # single domain
    python scripts/ingest.py --force         # drop existing collections and re-ingest

Performance notes:
  - With image captioning: ~4 s/image × 1 479 images ≈ 100 min total (all domains)
  - Without captioning:    ~1–3 min total (all domains)
  - The --no-images path is recommended for the first run / testing.
"""
import sys
import logging
import argparse
from pathlib import Path

# Make src importable from the project root
sys.path.insert(0, str(Path(__file__).parent.parent))

import chromadb
from tqdm import tqdm

from src.config import CHROMA_DIR, DOMAIN_CONFIG, GOOGLE_API_KEY, EMBEDDING_MODEL
from src.ingestion.pdf_processor import extract_document_pages
from src.ingestion.chunker import iter_chunks
from src.tools.rag_tool import _GeminiDocEmbedder  # reuse the same embedder class

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_collection(
    client: chromadb.PersistentClient,
    name: str,
    embedder: _GeminiDocEmbedder,
) -> chromadb.Collection:
    return client.get_or_create_collection(
        name=name,
        embedding_function=embedder,
        metadata={"hnsw:space": "cosine"},
    )


def _drop_collection(client: chromadb.PersistentClient, name: str) -> None:
    try:
        client.delete_collection(name)
        logger.info("Coleção '%s' removida.", name)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Single-domain ingestion
# ---------------------------------------------------------------------------

def ingest_domain(
    client: chromadb.PersistentClient,
    embedder: _GeminiDocEmbedder,
    collection_name: str,
    domain_info: dict,
    caption_images: bool,
    force: bool,
    batch_size: int = 64,
) -> int:
    """Ingest one PDF into ChromaDB. Returns the number of chunks added."""
    from src.config import MATERIALS_DIR

    pdf_path = MATERIALS_DIR / domain_info["pdf"]
    if not pdf_path.exists():
        logger.warning("PDF não encontrado: %s — pulando.", pdf_path)
        return 0

    if force:
        _drop_collection(client, collection_name)

    col = _get_collection(client, collection_name, embedder)

    existing = col.count()
    if existing > 0 and not force:
        logger.info(
            "  Coleção '%s' já tem %d chunks. Use --force para reingerir.",
            collection_name, existing,
        )
        return existing

    # --- Extract pages ---
    logger.info("  Extraindo páginas de '%s'...", pdf_path.name)
    pages = extract_document_pages(
        pdf_path,
        caption_images=caption_images,
        rate_limit_delay=4.0 if caption_images else 0.0,
    )
    logger.info("  %d páginas extraídas.", len(pages))

    # --- Build chunks ---
    all_chunks: list[dict] = []
    for page_data in pages:
        for chunk in iter_chunks(
            page_content=page_data["content"],
            document=domain_info["pdf"],
            page=page_data["page"],
            section=page_data["section"],
            collection_name=collection_name,
        ):
            all_chunks.append(chunk)

    logger.info("  %d chunks gerados. Inserindo no ChromaDB...", len(all_chunks))

    # --- Batch insert ---
    for start in tqdm(range(0, len(all_chunks), batch_size), desc=f"  {collection_name}"):
        batch = all_chunks[start : start + batch_size]
        col.add(
            ids=[c["id"] for c in batch],
            documents=[c["child_text"] for c in batch],
            metadatas=[c["metadata"] for c in batch],
        )

    total = col.count()
    logger.info("  Coleção '%s': %d chunks indexados.", collection_name, total)
    return total


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest aeronautical PDFs into ChromaDB")
    parser.add_argument(
        "--no-images", action="store_true",
        help="Skip Gemini image captioning (much faster, lower quality for visual content)",
    )
    parser.add_argument(
        "--domain", default=None,
        choices=list(DOMAIN_CONFIG.keys()),
        help="Ingest a single domain instead of all",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Drop and re-create existing collections",
    )
    args = parser.parse_args()

    caption_images = not args.no_images
    domains_to_run = (
        {args.domain: DOMAIN_CONFIG[args.domain]}
        if args.domain
        else DOMAIN_CONFIG
    )

    print("=" * 64)
    print("PIPELINE DE INGESTÃO — AGENTE AERONÁUTICO ANAC")
    print(f"Modo: {'com captioning de imagens' if caption_images else 'sem imagens (rápido)'}")
    print("=" * 64)

    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    embedder = _GeminiDocEmbedder(api_key=GOOGLE_API_KEY, model_name=EMBEDDING_MODEL)

    grand_total = 0
    for coll_name, info in domains_to_run.items():
        print(f"\n[{info['name'].upper()}]")
        n = ingest_domain(
            client=client,
            embedder=embedder,
            collection_name=coll_name,
            domain_info=info,
            caption_images=caption_images,
            force=args.force,
        )
        grand_total += n

    print("\n" + "=" * 64)
    print(f"CONCLUÍDO — {grand_total} chunks totais no ChromaDB")
    print(f"Banco em: {CHROMA_DIR}")
    print("=" * 64)
    print("\nPróximo passo: execute  adk web  na raiz do projeto.")


if __name__ == "__main__":
    main()
