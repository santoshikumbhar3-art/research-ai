from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents(
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL, filename TEXT NOT NULL, file_key TEXT NOT NULL,
  status TEXT NOT NULL, error TEXT, pages INTEGER DEFAULT 0, chunks INTEGER DEFAULT 0,
  size_bytes INTEGER DEFAULT 0, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_docs_user ON documents(user_id);
CREATE TABLE IF NOT EXISTS conversations(
  id TEXT PRIMARY KEY, user_id TEXT NOT NULL, title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_conv_user ON conversations(user_id);
CREATE TABLE IF NOT EXISTS messages(
  id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL, role TEXT NOT NULL,
  content TEXT NOT NULL, meta TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_msg_conv ON messages(conversation_id);
CREATE TABLE IF NOT EXISTS chunks(
  key TEXT PRIMARY KEY, user_id TEXT NOT NULL, doc_id TEXT NOT NULL, filename TEXT NOT NULL,
  page INTEGER NOT NULL, idx INTEGER NOT NULL, text TEXT NOT NULL, vector TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_chunks_user ON chunks(user_id);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """SQLite metadata store (documents, conversations). Every query is scoped by user_id."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def conn(self) -> Iterator[sqlite3.Connection]:
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()

    # documents
    def add_document(self, user_id: str, filename: str, file_key: str, size: int, doc_id: Optional[str] = None) -> dict:
        doc_id = doc_id or uuid.uuid4().hex
        with self.conn() as c:
            c.execute("INSERT INTO documents(id,user_id,filename,file_key,status,size_bytes,created_at) VALUES(?,?,?,?,?,?,?)",
                      (doc_id, user_id, filename, file_key, "processing", size, now()))
        return self.get_document(user_id, doc_id)  # type: ignore[return-value]

    def update_document(self, doc_id: str, **fields) -> None:
        allowed = {"status", "error", "pages", "chunks"}
        assert set(fields) <= allowed
        sets = ",".join(f"{k}=?" for k in fields)
        with self.conn() as c:
            c.execute(f"UPDATE documents SET {sets} WHERE id=?", (*fields.values(), doc_id))

    def get_document(self, user_id: str, doc_id: str) -> Optional[dict]:
        with self.conn() as c:
            r = c.execute("SELECT * FROM documents WHERE id=? AND user_id=?", (doc_id, user_id)).fetchone()
        return dict(r) if r else None

    def list_documents(self, user_id: str) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM documents WHERE user_id=? ORDER BY created_at DESC", (user_id,))]

    def delete_document(self, user_id: str, doc_id: str) -> None:
        with self.conn() as c:
            c.execute("DELETE FROM documents WHERE id=? AND user_id=?", (doc_id, user_id))

    # conversations
    def create_conversation(self, user_id: str, title: str) -> str:
        cid = uuid.uuid4().hex
        t = now()
        with self.conn() as c:
            c.execute("INSERT INTO conversations VALUES(?,?,?,?,?)", (cid, user_id, title[:80], t, t))
        return cid

    def get_conversation(self, user_id: str, cid: str) -> Optional[dict]:
        with self.conn() as c:
            r = c.execute("SELECT * FROM conversations WHERE id=? AND user_id=?", (cid, user_id)).fetchone()
        return dict(r) if r else None

    def list_conversations(self, user_id: str) -> list[dict]:
        with self.conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM conversations WHERE user_id=? ORDER BY updated_at DESC", (user_id,))]

    def delete_conversation(self, user_id: str, cid: str) -> bool:
        if not self.get_conversation(user_id, cid):
            return False
        with self.conn() as c:
            c.execute("DELETE FROM messages WHERE conversation_id=?", (cid,))
            c.execute("DELETE FROM conversations WHERE id=?", (cid,))
        return True

    def add_message(self, cid: str, role: str, content: str, meta: Optional[dict] = None) -> None:
        with self.conn() as c:
            c.execute("INSERT INTO messages(conversation_id,role,content,meta,created_at) VALUES(?,?,?,?,?)",
                      (cid, role, content, json.dumps(meta or {}), now()))
            c.execute("UPDATE conversations SET updated_at=? WHERE id=?", (now(), cid))

    def get_messages(self, cid: str, limit: Optional[int] = None) -> list[dict]:
        with self.conn() as c:
            rows = [dict(r) for r in c.execute("SELECT * FROM messages WHERE conversation_id=? ORDER BY id", (cid,))]
        for r in rows:
            r["meta"] = json.loads(r["meta"])
        return rows[-limit:] if limit else rows
