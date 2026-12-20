from __future__ import annotations

import io
import re

from pypdf import PdfReader


class PdfError(ValueError):
    pass


def extract_pages(data: bytes, max_pages: int) -> list[tuple[int, str]]:
    """Return [(1-based page number, cleaned text)] for pages that contain text."""
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise PdfError("Encrypted PDFs are not supported.")
        if len(reader.pages) > max_pages:
            raise PdfError(f"PDF has more than {max_pages} pages.")
        out = []
        for i, page in enumerate(reader.pages, start=1):
            text = re.sub(r"[ \t\r\f\v]+", " ", page.extract_text() or "")
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            if text:
                out.append((i, text))
    except PdfError:
        raise
    except Exception as exc:  # malformed PDFs raise many exception types
        raise PdfError("The PDF could not be parsed.") from exc
    if not out:
        raise PdfError("No extractable text found (scanned PDFs need OCR, which is not implemented).")
    return out
