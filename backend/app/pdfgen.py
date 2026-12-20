"""Small helper that builds PDFs from page texts (used by tests and the evaluation corpus; needs reportlab, a dev dependency)."""
from __future__ import annotations

import io
from xml.sax.saxutils import escape


def make_pdf(pages: list[str]) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate

    buf = io.BytesIO()
    style = getSampleStyleSheet()["BodyText"]
    story = []
    for i, text in enumerate(pages):
        if i:
            story.append(PageBreak())
        story.append(Paragraph(escape(text), style))
    SimpleDocTemplate(buf, pagesize=A4).build(story)
    return buf.getvalue()
