from __future__ import annotations

import logging
import re
import time
from typing import Optional

from fastapi import HTTPException

from .config import Settings
from .db import Database
from .models import ChatResponse, Citation, Latency
from .rag.chunking import chunk_pages
from .rag.embeddings import Embedder
from .rag.llm import LLM, NOT_SUPPORTED
from .rag.pdf import PdfError, extract_pages
from .rag.rerank import lexical_rerank
from .rag.vectorstore import VectorRecord, VectorStore, chunk_key
from .security import sanitize_question
from .storage import FileStore

log = logging.getLogger("rip.pipeline")
REFUSAL = "I couldn't find support for that in your uploaded documents, so I won't guess. Try rephrasing or uploading a relevant document."
_CITE = re.compile(r"\[(\d+)\]")


class RAGPipeline:
    def __init__(self, settings: Settings, db: Database, files: FileStore, embedder: Embedder, store: VectorStore, llm: LLM):
        self.s, self.db, self.files, self.embedder, self.store, self.llm = settings, db, files, embedder, store, llm

    # ---------- ingestion ----------
    def ingest(self, user_id: str, doc_id: str) -> None:
        doc = self.db.get_document(user_id, doc_id)
        if not doc:
            return
        try:
            pages = extract_pages(self.files.read(doc["file_key"]), self.s.max_pages)
            chunks = chunk_pages(pages, self.s.chunk_size, self.s.chunk_overlap)
            vectors = self.embedder.embed_documents([c.text for c in chunks])
            self.store.upsert([VectorRecord(chunk_key(doc_id, c.index), user_id, doc_id, doc["filename"], c.page, c.index, c.text, v)
                               for c, v in zip(chunks, vectors)])
            self.db.update_document(doc_id, status="ready", pages=len(pages), chunks=len(chunks), error=None)
        except PdfError as exc:
            self.db.update_document(doc_id, status="failed", error=str(exc))
        except Exception:  # never leak internals to the client; full detail goes to logs
            log.exception("ingestion failed for %s", doc_id)
            self.db.update_document(doc_id, status="failed", error="Processing failed. Please try again.")

    def delete_document(self, user_id: str, doc_id: str) -> bool:
        doc = self.db.get_document(user_id, doc_id)
        if not doc:
            return False
        self.store.delete_document(user_id, doc_id, doc["chunks"])
        self.files.delete(doc["file_key"])
        self.db.delete_document(user_id, doc_id)
        return True

    # ---------- retrieval ----------
    def retrieve(self, user_id: str, query: str, doc_ids: Optional[list[str]] = None):
        hits = self.store.query(self.embedder.embed_query(query), self.s.candidate_k, user_id, doc_ids)
        if self.s.rerank_enabled:
            hits = lexical_rerank(query, hits)
        return hits[: self.s.top_k]

    # ---------- answering ----------
    def answer(self, user_id: str, question: str, conversation_id: Optional[str] = None,
               document_ids: Optional[list[str]] = None) -> ChatResponse:
        t0 = time.perf_counter()
        question = sanitize_question(question, self.s.max_question_chars)
        if not question:
            raise HTTPException(422, "Question is empty.")
        if document_ids:
            for d in document_ids:
                doc = self.db.get_document(user_id, d)
                if not doc or doc["status"] != "ready":
                    raise HTTPException(404, "Document not found or not ready.")
        if conversation_id:
            if not self.db.get_conversation(user_id, conversation_id):
                raise HTTPException(404, "Conversation not found.")
        else:
            conversation_id = self.db.create_conversation(user_id, question)
        history = self.db.get_messages(conversation_id, self.s.history_messages)

        t1 = time.perf_counter()
        rewritten = self.llm.rewrite(question, history) if history else question
        t2 = time.perf_counter()
        hits = self.retrieve(user_id, rewritten, document_ids)
        t3 = time.perf_counter()

        supported = bool(hits) and hits[0].final >= self.s.effective_min_score
        answer, cited = REFUSAL, []
        if supported:
            text = self.llm.generate(question, hits, history).strip()
            if not text or text.upper().startswith(NOT_SUPPORTED):
                supported = False
            else:
                nums = sorted({int(n) for n in _CITE.findall(text) if 1 <= int(n) <= len(hits)})
                cited = [hits[n - 1] for n in nums]
                if not cited:  # model didn't cite: refuse rather than present an unattributed claim
                    supported = False
                else:
                    answer = text
        t4 = time.perf_counter()

        citations = [Citation(n=hits.index(h) + 1, document_id=h.doc_id, filename=h.filename, page=h.page,
                              snippet=h.text[:280], score=round(h.final, 4)) for h in cited]
        lat = Latency(rewrite_ms=(t2 - t1) * 1000, retrieval_ms=(t3 - t2) * 1000, generation_ms=(t4 - t3) * 1000, total_ms=(t4 - t0) * 1000)
        self.db.add_message(conversation_id, "user", question)
        self.db.add_message(conversation_id, "assistant", answer, {"supported": supported, "citations": [c.model_dump() for c in citations]})
        log.info("chat user=%s supported=%s retrieval_ms=%.1f total_ms=%.1f", user_id, supported, lat.retrieval_ms, lat.total_ms)
        return ChatResponse(conversation_id=conversation_id, answer=answer, supported=supported, citations=citations,
                            rewritten_query=rewritten, latency=lat)
