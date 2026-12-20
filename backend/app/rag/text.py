from __future__ import annotations

import re

STOPWORDS = frozenset("""a an the and or but if then of in on at to for from by with about as is are was were be been being it its this that these those
what which who whom how why when where do does did can could should would will may might must not no yes than so such into over under between
their there they them he she his her we our you your i me my also more most some any each other per via""".split())

_WORD = re.compile(r"[a-z0-9]+")


def stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def terms(text: str) -> list[str]:
    return [stem(w) for w in _WORD.findall(text.lower()) if w not in STOPWORDS and len(w) > 1]


_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")


def sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENT.split(text) if s.strip()]
