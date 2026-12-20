from __future__ import annotations

import json
import logging
import sys
import uuid
from dataclasses import dataclass
from typing import Optional

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings
from .db import Database
from .models import (ChatRequest, ChatResponse, Conversation, ConversationSummary, Document, Message, Stats)
from .pipeline import RAGPipeline
from .rag.embeddings import BedrockEmbedder, HashingEmbedder
from .rag.llm import BedrockLLM, LocalExtractiveLLM
from .rag.vectorstore import LocalVectorStore, S3VectorsStore
from .security import User, make_authenticator, validate_upload
from .storage import LocalFileStore, S3FileStore


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"level": record.levelname, "logger": record.name, "msg": record.getMessage()})


def setup_logging():
    h = logging.StreamHandler(sys.stdout)  # App Runner/ECS ship stdout to CloudWatch Logs
    h.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [h]
    root.setLevel(logging.INFO)


@dataclass
class Services:
    db: Database
    pipeline: RAGPipeline


def build_services(settings: Settings) -> Services:
    db = Database(settings.db_path)
    if settings.mode == "local":
        files = LocalFileStore(settings.data_dir / "files")
        embedder, store, llm = HashingEmbedder(settings.local_embed_dim), LocalVectorStore(db), LocalExtractiveLLM()
    else:
        import boto3  # imported lazily so local mode never needs AWS

        if not (settings.s3_bucket and settings.s3_vector_bucket):
            raise RuntimeError("mode=aws requires RIP_S3_BUCKET and RIP_S3_VECTOR_BUCKET")
        sess = boto3.Session(region_name=settings.aws_region)  # credentials come from the default chain / IAM role
        files = S3FileStore(sess.client("s3"), settings.s3_bucket)
        bedrock = sess.client("bedrock-runtime")
        embedder = BedrockEmbedder(bedrock, settings.embed_model_id, settings.embed_dim)
        store = S3VectorsStore(sess.client("s3vectors"), settings.s3_vector_bucket, settings.s3_vector_index)
        llm = BedrockLLM(bedrock, settings.llm_model_id)
    return Services(db, RAGPipeline(settings, db, files, embedder, store, llm))


def _doc(d: dict) -> Document:
    return Document(id=d["id"], filename=d["filename"], status=d["status"], error=d["error"], pages=d["pages"],
                    chunks=d["chunks"], size_bytes=d["size_bytes"], created_at=d["created_at"])


def create_app(settings: Optional[Settings] = None, services: Optional[Services] = None, key_getter=None) -> FastAPI:
    settings = settings or Settings()
    setup_logging()
    svc = services or build_services(settings)
    auth = make_authenticator(settings, key_getter)
    app = FastAPI(title="AI Research Intelligence Platform", version="1.0.0")
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_methods=["GET", "POST", "DELETE"],
                       allow_headers=["Authorization", "Content-Type", "X-User-Id"])

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                             "Cache-Control": "no-store", "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'"})
        return resp

    def user(request: Request) -> User:
        return auth(request)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "mode": settings.mode}

    @app.get("/api/stats", response_model=Stats)
    def stats(u: User = Depends(user)):
        docs = svc.db.list_documents(u.id)
        return Stats(documents=len(docs), ready=sum(d["status"] == "ready" for d in docs), chunks=sum(d["chunks"] for d in docs),
                     conversations=len(svc.db.list_conversations(u.id)), mode=settings.mode, auth_mode=settings.auth_mode)

    @app.post("/api/documents", response_model=Document, status_code=202)
    async def upload(background: BackgroundTasks, file: UploadFile = File(...), u: User = Depends(user)):
        limit = settings.max_upload_mb * 1024 * 1024
        data = await file.read(limit + 1)  # bounded read: never buffer more than limit+1 bytes
        name = validate_upload(file.filename or "", file.content_type, data, settings.max_upload_mb)
        doc_id = uuid.uuid4().hex
        key = svc.pipeline.files.save(u.id, doc_id, name, data)
        doc = svc.db.add_document(u.id, name, key, len(data), doc_id)
        background.add_task(svc.pipeline.ingest, u.id, doc_id)
        return _doc(doc)

    @app.get("/api/documents", response_model=list[Document])
    def list_documents(u: User = Depends(user)):
        return [_doc(d) for d in svc.db.list_documents(u.id)]

    @app.get("/api/documents/{doc_id}", response_model=Document)
    def get_document(doc_id: str, u: User = Depends(user)):
        d = svc.db.get_document(u.id, doc_id)
        if not d:
            raise HTTPException(404, "Document not found.")
        return _doc(d)

    @app.delete("/api/documents/{doc_id}", status_code=204)
    def delete_document(doc_id: str, u: User = Depends(user)):
        if not svc.pipeline.delete_document(u.id, doc_id):
            raise HTTPException(404, "Document not found.")

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(req: ChatRequest, u: User = Depends(user)):
        return svc.pipeline.answer(u.id, req.question, req.conversation_id, req.document_ids)

    @app.get("/api/conversations", response_model=list[ConversationSummary])
    def conversations(u: User = Depends(user)):
        return [ConversationSummary(id=c["id"], title=c["title"], updated_at=c["updated_at"]) for c in svc.db.list_conversations(u.id)]

    @app.get("/api/conversations/{cid}", response_model=Conversation)
    def conversation(cid: str, u: User = Depends(user)):
        c = svc.db.get_conversation(u.id, cid)
        if not c:
            raise HTTPException(404, "Conversation not found.")
        msgs = [Message(role=m["role"], content=m["content"], meta=m["meta"], created_at=m["created_at"]) for m in svc.db.get_messages(cid)]
        return Conversation(id=c["id"], title=c["title"], updated_at=c["updated_at"], messages=msgs)

    @app.delete("/api/conversations/{cid}", status_code=204)
    def delete_conversation(cid: str, u: User = Depends(user)):
        if not svc.db.delete_conversation(u.id, cid):
            raise HTTPException(404, "Conversation not found.")

    return app


def app_factory() -> FastAPI:  # uvicorn app.main:app_factory --factory
    return create_app()
