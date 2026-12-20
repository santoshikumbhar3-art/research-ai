from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional, Protocol

import numpy as np

from ..db import Database


@dataclass
class Hit:
    key: str
    doc_id: str
    filename: str
    page: int
    text: str
    score: float                 # raw vector similarity (cosine)
    final: float = 0.0           # after optional reranking

    def __post_init__(self):
        if not self.final:
            self.final = self.score


@dataclass
class VectorRecord:
    key: str
    user_id: str
    doc_id: str
    filename: str
    page: int
    idx: int
    text: str
    vector: list[float]


class VectorStore(Protocol):
    def upsert(self, records: list[VectorRecord]) -> None: ...
    def query(self, vector: list[float], top_k: int, user_id: str, doc_ids: Optional[list[str]] = None) -> list[Hit]: ...
    def delete_document(self, user_id: str, doc_id: str, n_chunks: int) -> None: ...


def chunk_key(doc_id: str, idx: int) -> str:
    return f"{doc_id}:{idx}"


class LocalVectorStore:
    """Brute-force cosine search over vectors persisted in SQLite. Fine for thousands of chunks, not for production scale."""

    def __init__(self, db: Database):
        self.db = db

    def upsert(self, records):
        with self.db.conn() as c:
            c.executemany("INSERT OR REPLACE INTO chunks VALUES(?,?,?,?,?,?,?,?)",
                          [(r.key, r.user_id, r.doc_id, r.filename, r.page, r.idx, r.text, json.dumps(r.vector)) for r in records])

    def query(self, vector, top_k, user_id, doc_ids=None):
        sql, args = "SELECT * FROM chunks WHERE user_id=?", [user_id]
        if doc_ids:
            sql += f" AND doc_id IN ({','.join('?' * len(doc_ids))})"
            args += list(doc_ids)
        with self.db.conn() as c:
            rows = c.execute(sql, args).fetchall()
        if not rows:
            return []
        mat = np.array([json.loads(r["vector"]) for r in rows], dtype=np.float64)
        q = np.array(vector, dtype=np.float64)
        sims = mat @ q / (np.linalg.norm(mat, axis=1) * (np.linalg.norm(q) or 1.0) + 1e-12)
        order = np.argsort(-sims)[:top_k]
        return [Hit(rows[i]["key"], rows[i]["doc_id"], rows[i]["filename"], rows[i]["page"], rows[i]["text"], float(sims[i])) for i in order]

    def delete_document(self, user_id, doc_id, n_chunks):
        with self.db.conn() as c:
            c.execute("DELETE FROM chunks WHERE user_id=? AND doc_id=?", (user_id, doc_id))


class S3VectorsStore:
    """Amazon S3 Vectors (boto3 client 's3vectors'). Every query carries a mandatory user_id metadata filter."""

    MAX_PUT = 500

    def __init__(self, client, vector_bucket: str, index: str):
        self.client, self.bucket, self.index = client, vector_bucket, index

    def upsert(self, records):
        for i in range(0, len(records), self.MAX_PUT):
            batch = records[i:i + self.MAX_PUT]
            self.client.put_vectors(
                vectorBucketName=self.bucket, indexName=self.index,
                vectors=[{"key": r.key, "data": {"float32": [float(x) for x in r.vector]},
                          "metadata": {"user_id": r.user_id, "doc_id": r.doc_id, "filename": r.filename,
                                       "page": r.page, "idx": r.idx, "text": r.text}} for r in batch])

    def query(self, vector, top_k, user_id, doc_ids=None):
        flt: dict = {"user_id": {"$eq": user_id}}
        if doc_ids:
            flt = {"$and": [flt, {"doc_id": {"$in": list(doc_ids)}}]}
        resp = self.client.query_vectors(
            vectorBucketName=self.bucket, indexName=self.index, queryVector={"float32": [float(x) for x in vector]},
            topK=min(top_k, 100), filter=flt, returnMetadata=True, returnDistance=True)
        hits = []
        for v in resp.get("vectors", []):
            m = v.get("metadata", {})
            if m.get("user_id") != user_id:  # defence in depth
                continue
            hits.append(Hit(v["key"], m["doc_id"], m["filename"], int(m["page"]), m["text"], 1.0 - float(v.get("distance", 1.0))))
        return hits

    def delete_document(self, user_id, doc_id, n_chunks):
        keys = [chunk_key(doc_id, i) for i in range(n_chunks)]
        for i in range(0, len(keys), 500):
            self.client.delete_vectors(vectorBucketName=self.bucket, indexName=self.index, keys=keys[i:i + 500])
