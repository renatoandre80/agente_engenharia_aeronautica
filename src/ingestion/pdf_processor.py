"""
PDF extraction with optional Gemini image captioning.

Extracts structured page content (text + image captions) from aeronautical PDFs.
Images smaller than 80×80 px are skipped (decorations, bullets, borders).
"""
import io
import time
import base64
import logging
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
from google import genai
from google.genai import types

from src.config import GOOGLE_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=GOOGLE_API_KEY)
    return _client


_CAPTION_PROMPT = (
    "Você é um especialista em engenharia aeronáutica. "
    "Analise esta imagem extraída de um documento técnico da ANAC e descreva:\n"
    "1. O que está sendo mostrado (componente, gráfico, diagrama ou esquema)\n"
    "2. Todos os valores numéricos, unidades, labels e legendas visíveis\n"
    "3. O conceito técnico aeronáutico que esta imagem ilustra\n"
    "Seja preciso e use terminologia técnica em português."
)


def caption_image(image_bytes: bytes, retries: int = 3) -> str:
    """Caption an aeronautical image using Gemini, with exponential-backoff retry."""
    try:
        img = Image.open(io.BytesIO(image_bytes))
        if img.width < 80 or img.height < 80:
            return ""
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        png_bytes = buf.getvalue()
    except Exception:
        return ""

    for attempt in range(retries):
        try:
            response = _get_client().models.generate_content(
                model=GEMINI_MODEL,
                contents=[
                    types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
                    _CAPTION_PROMPT,
                ],
            )
            return f"[FIGURA: {response.text.strip()}]"
        except Exception as exc:
            wait = 2 ** attempt * 5
            logger.warning("Captioning falhou (tentativa %d): %s. Aguardando %ds.", attempt + 1, exc, wait)
            if attempt < retries - 1:
                time.sleep(wait)

    return "[FIGURA: imagem técnica aeronáutica]"


def extract_document_pages(
    pdf_path: Path,
    caption_images: bool = True,
    rate_limit_delay: float = 4.0,
) -> list[dict]:
    """
    Extract content from every page of a PDF.

    Returns a list of dicts:
        page      (int)  : 1-based page number
        content   (str)  : raw text + optional image captions
        section   (str)  : nearest TOC section title
    """
    pages_data: list[dict] = []

    with fitz.open(str(pdf_path)) as doc:
        toc = doc.get_toc()  # [(level, title, page_num), ...]

        for page_num, page in enumerate(doc, start=1):
            text = page.get_text("text", sort=True).strip()
            image_captions: list[str] = []

            if caption_images:
                for img_info in page.get_images(full=True):
                    xref = img_info[0]
                    try:
                        base_img = doc.extract_image(xref)
                        if base_img:
                            caption = caption_image(base_img["image"])
                            if caption:
                                image_captions.append(caption)
                                time.sleep(rate_limit_delay)
                    except Exception as exc:
                        logger.debug("Erro ao extrair imagem xref=%d: %s", xref, exc)

            content = text
            if image_captions:
                content += "\n\n" + "\n\n".join(image_captions)

            if not content.strip():
                continue

            pages_data.append({
                "page": page_num,
                "content": content,
                "section": _section_for_page(toc, page_num),
            })

    return pages_data


def _section_for_page(toc: list, page_num: int) -> str:
    section = "Introdução"
    for _level, title, toc_page in toc:
        if toc_page <= page_num:
            section = title
        else:
            break
    return section
