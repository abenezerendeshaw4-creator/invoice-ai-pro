from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.extraction.types import ExtractionError

MIN_TEXT_CHARS = 20


def extract_text(path: Path, content_type: str) -> str:
    if content_type == "text/plain":
        text = path.read_text(encoding="utf-8", errors="replace")
    elif content_type == "application/pdf":
        text = _pdf_text(path)
    else:
        raise ExtractionError(f"Unsupported content type: {content_type}")

    if len(text.strip()) < MIN_TEXT_CHARS:
        # Typical of scanned PDFs: there is no text layer, so OCR would be needed.
        raise ExtractionError("Document contains no extractable text (scanned image?)")
    return text


def _pdf_text(path: Path) -> str:
    try:
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except PdfReadError as exc:
        raise ExtractionError(f"Unreadable PDF: {exc}") from exc
