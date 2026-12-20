from __future__ import annotations

import json
import zlib
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

import numpy as np

from .text import terms


class Embedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...


class HashingEmbedder:
    """LOCAL-ONLY, dependency-free lexical embedder (signed hashed unigrams+bigrams, sublinear tf, L2-normalised).

    It captures word overlap, NOT semantics. It exists so the app and tests run without AWS; it is not a
    substitute for Bedrock embeddings and metrics measured with it must not be quoted as such.
    """

    def __init__(self, dim: int = 512):
        self.dim = dim

    def _vec(self, text: str) -> list[float]:
        toks = terms(text)
        grams = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
        v = np.zeros(self.dim, dtype=np.float64)
        counts: dict[str, int] = {}
        for g in grams:
            counts[g] = counts.get(g, 0) + 1
        for g, c in counts.items():
            h = zlib.crc32(g.encode())
            v[h % self.dim] += (1.0 if (h >> 31) & 1 else -1.0) * (1.0 + np.log(c)) * (1.0 if "_" not in g else 0.7)
        n = np.linalg.norm(v)
        return (v / n if n else v).tolist()

    def embed_documents(self, texts):
        return [self._vec(t) for t in texts]

    def embed_query(self, text):
        return self._vec(text)


class BedrockEmbedder:
    """Amazon Titan Text Embeddings V2 via bedrock-runtime InvokeModel."""

    def __init__(self, client, model_id: str, dim: int = 1024, workers: int = 8):
        self.client, self.model_id, self.dim, self.workers = client, model_id, dim, workers

    def _one(self, text: str) -> list[float]:
        body = json.dumps({"inputText": text[:8000], "dimensions": self.dim, "normalize": True})
        resp = self.client.invoke_model(modelId=self.model_id, body=body, contentType="application/json", accept="application/json")
        return json.loads(resp["body"].read())["embedding"]

    def embed_documents(self, texts):
        with ThreadPoolExecutor(self.workers) as ex:
            return list(ex.map(self._one, texts))

    def embed_query(self, text):
        return self._one(text)
