from __future__ import annotations

from dataclasses import dataclass

from .text import sentences


@dataclass
class Chunk:
    index: int
    page: int
    text: str


def chunk_pages(pages: list[tuple[int, str]], size: int = 900, overlap: int = 150) -> list[Chunk]:
    """Sentence-aware chunking that never crosses a page boundary, so every chunk has an exact page number."""
    chunks: list[Chunk] = []
    for page, text in pages:
        sents: list[str] = []
        for s in sentences(text.replace("\n", " ")):
            while len(s) > size:  # hard-split pathological sentences
                sents.append(s[:size])
                s = s[size:]
            sents.append(s)
        cur: list[str] = []
        cur_len = 0
        for s in sents:
            if cur and cur_len + len(s) + 1 > size:
                chunks.append(Chunk(len(chunks), page, " ".join(cur)))
                tail: list[str] = []
                n = 0
                for t in reversed(cur):  # carry trailing sentences as overlap
                    if n + len(t) > overlap:
                        break
                    tail.insert(0, t)
                    n += len(t) + 1
                cur, cur_len = tail, n
            cur.append(s)
            cur_len += len(s) + 1
        if cur:
            joined = " ".join(cur)
            if not chunks or chunks[-1].page != page or chunks[-1].text != joined:
                chunks.append(Chunk(len(chunks), page, joined))
    return chunks
