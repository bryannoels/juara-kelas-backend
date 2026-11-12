import hashlib
import io
import math
import pymupdf

from google.genai import types
from google import genai
from pptx import Presentation
from pypdf import PdfReader


from config import (
    ALLOWED_MATERIAL_EXT,
    CHUNK_CHARS,
    CHUNK_OVERLAP,
    EMBED_MODEL,
    GEMINI_API_KEY,
    MATERIAL_MAX_BYTES,
    OCR_MAX_PAGES,
    OCR_MODEL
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
    if ext == ".pdf":
        return _extract_pdf(data)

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


def _ocr_page(png_bytes: bytes) -> str:
    """Ask Gemini to transcribe one scanned page. Returns '' if the page is blank."""
    response = _client.models.generate_content(
        model=OCR_MODEL,
        contents=[
            types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
            "Transkripsikan semua teks pada halaman ini persis seperti tertulis. "
            "Jika ada rumus, tulis dengan format LaTeX di antara $...$. "
            "Jangan menambah penjelasan. Jika halaman kosong, jawab dengan teks kosong.",
        ],
        config=types.GenerateContentConfig(temperature=0, max_output_tokens=4000),
    )
    return (response.text or "").strip()


def _extract_pdf(data: bytes) -> list[dict]:
    reader = PdfReader(io.BytesIO(data))
    pages = [(i, (p.extract_text() or "").strip()) for i, p in enumerate(reader.pages, start=1)]
    blocks = [{"text": t, "location": f"halaman {i}"} for i, t in pages if t]

    scanned = [i for i, t in pages if not t]
    if scanned:
        if len(scanned) > OCR_MAX_PAGES:
            raise MaterialError(f"Terlalu banyak halaman scan ({len(scanned)}). Maksimal {OCR_MAX_PAGES}.")
        doc = pymupdf.open(stream=data, filetype="pdf")
        for i in scanned:
            pix = doc[i - 1].get_pixmap(dpi=150)
            text = _ocr_page(pix.tobytes("png"))
            if text:
                blocks.append({"text": text, "location": f"halaman {i} (OCR)"})

    if not blocks:
        raise MaterialError("PDF ini tidak punya teks yang bisa dibaca.")
    return blocks