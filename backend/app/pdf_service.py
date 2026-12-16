import io

import pdfplumber

from .errors import AppError

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 5


def extract_text(data: bytes) -> tuple[str, list[str]]:
    """Return (text, hyperlink URLs). Raise AppError for unusable files."""
    if len(data) > MAX_BYTES:
        raise AppError(413, "FILE_TOO_LARGE", "The file must be 5 MB or smaller.")
    if not data.startswith(b"%PDF"):
        raise AppError(415, "NOT_PDF", "Please upload a valid PDF file.")
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if len(pdf.pages) > MAX_PAGES:
                raise AppError(422, "TOO_MANY_PAGES", "Resumes can be up to 5 pages.")
            text = "\n".join(page.extract_text() or "" for page in pdf.pages).strip()
            # Links behind words like "GitHub" are not in the visible text.
            urls = [h["uri"] for page in pdf.pages for h in page.hyperlinks if h.get("uri")]
    except AppError:
        raise
    except Exception:
        raise AppError(422, "UNREADABLE_PDF", "This PDF is damaged or password-protected.")
    if len(text) < 100:
        raise AppError(422, "NO_TEXT", "No readable text found. Scanned resumes are not supported.")
    return text, urls
