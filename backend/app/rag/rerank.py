from __future__ import annotations

from .text import terms
from .vectorstore import Hit


def lexical_rerank(query: str, hits: list[Hit], weight: float = 0.3) -> list[Hit]:
    """Blend vector similarity with query-term coverage. Cheap local reranker (Bedrock Rerank API is not used)."""
    q = set(terms(query))
    for h in hits:
        cov = len(q & set(terms(h.text))) / len(q) if q else 0.0
        h.final = (1 - weight) * h.score + weight * cov
    return sorted(hits, key=lambda h: h.final, reverse=True)
