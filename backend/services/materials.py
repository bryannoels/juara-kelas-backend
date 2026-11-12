import hashlib
import io
import math

from google.genai import types
from google import genai
from pptx import Presentation

from config import (
    ALLOWED_MATERIAL_EXT,
    CHUNK_CHARS,
    CHUNK_OVERLAP,
    EMBED_MODEL,
    GEMINI_API_KEY,
    MATERIAL_MAX_BYTES,
)

_client = genai.Client(api_key=GEMINI_API_KEY)


class MaterialError(ValueError):
    pass


def extract_text(filename: str, data: bytes) -> list[dict]:
    """Return a list of {'text', 'location'} blocks. Slides are kept separate for source labels."""
    name = filename.lower()
    ext = next((e for e in ALLOWED_MATERIAL_EXT if name.endswith(e)), None)
    if ext is None:
        raise MaterialError("Format harus .txt, .md, atau .pptx.")
    if len(data) > MATERIAL_MAX_BYTES:
        raise MaterialError("Ukuran file maksimal 5 MB.")

    if ext in (".txt", ".md"):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise MaterialError("File teks harus berenkode UTF-8.")
        return [{"text": text, "location": "dokumen"}]

    prs = Presentation(io.BytesIO(data))
    blocks = []
    for i, slide in enumerate(prs.slides, start=1):
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                parts.append(shape.text_frame.text)
        if slide.has_notes_slide:
            parts.append(slide.notes_slide.notes_text_frame.text)
        text = "\n".join(p for p in parts if p.strip())
        if text.strip():
            blocks.append({"text": text, "location": f"slide {i}"})
    if not blocks:
        raise MaterialError("Slide tidak memiliki teks yang bisa dibaca.")
    return blocks


def chunk_blocks(blocks: list[dict]) -> list[dict]:
    """Split each block into overlapping chunks. Overlap keeps sentences that cross a boundary."""
    chunks = []
    step = CHUNK_CHARS - CHUNK_OVERLAP
    for block in blocks:
        text = " ".join(block["text"].split())
        if not text:
            continue
        start = 0
        while start < len(text):
            piece = text[start:start + CHUNK_CHARS].strip()
            if piece:
                chunks.append({"text": piece, "location": block["location"]})
            if start + CHUNK_CHARS >= len(text):
                break
            start += step
    return chunks


def content_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def embed_texts(texts: list[str], task_type: str) -> list[list[float]]:
    """Embed in batches of 50. task_type is RETRIEVAL_DOCUMENT for chunks, RETRIEVAL_QUERY for queries."""
    vectors: list[list[float]] = []
    for i in range(0, len(texts), 50):
        batch = texts[i:i + 50]
        result = _client.models.embed_content(
            model=EMBED_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        vectors.extend(e.values for e in result.embeddings)
    return vectors


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0