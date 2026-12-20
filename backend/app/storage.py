from __future__ import annotations

from pathlib import Path
from typing import Protocol


class FileStore(Protocol):
    def save(self, user_id: str, doc_id: str, filename: str, data: bytes) -> str: ...
    def read(self, key: str) -> bytes: ...
    def delete(self, key: str) -> None: ...


def object_key(user_id: str, doc_id: str, filename: str) -> str:
    return f"users/{user_id}/{doc_id}/{filename}"


class LocalFileStore:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        p = (self.root / key).resolve()
        if self.root not in p.parents:  # path traversal guard
            raise ValueError("invalid key")
        return p

    def save(self, user_id, doc_id, filename, data):
        key = object_key(user_id, doc_id, filename)
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return key

    def read(self, key):
        return self._path(key).read_bytes()

    def delete(self, key):
        p = self._path(key)
        if p.exists():
            p.unlink()


class S3FileStore:
    """Private S3 bucket, server-side encryption, keys namespaced by user id."""

    def __init__(self, client, bucket: str):
        self.client, self.bucket = client, bucket

    def save(self, user_id, doc_id, filename, data):
        key = object_key(user_id, doc_id, filename)
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType="application/pdf",
                               ServerSideEncryption="AES256")
        return key

    def read(self, key):
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def delete(self, key):
        self.client.delete_object(Bucket=self.bucket, Key=key)
