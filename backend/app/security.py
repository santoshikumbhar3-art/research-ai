from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Optional

import jwt
from fastapi import HTTPException, Request

from .config import Settings

# ---------- upload validation ----------
_SAFE_NAME = re.compile(r"[^A-Za-z0-9._ -]")


def sanitize_filename(name: str) -> str:
    base = (name or "document.pdf").replace("\\", "/").split("/")[-1]
    base = _SAFE_NAME.sub("_", base).strip(" .") or "document.pdf"
    return base[:120]


def validate_upload(filename: str, content_type: Optional[str], data: bytes, max_mb: int) -> str:
    """Raise HTTPException for anything that is not a plausible PDF. Returns the sanitized filename."""
    name = sanitize_filename(filename)
    if not name.lower().endswith(".pdf"):
        raise HTTPException(415, "Only .pdf files are accepted.")
    if content_type and content_type.split(";")[0].strip().lower() not in ("application/pdf", "application/x-pdf", "application/octet-stream"):
        raise HTTPException(415, "Unsupported content type.")
    if not data:
        raise HTTPException(400, "Empty file.")
    if len(data) > max_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {max_mb} MB.")
    if not data.lstrip()[:5] == b"%PDF-":
        raise HTTPException(415, "File content is not a PDF.")
    return name


# ---------- prompt-injection defences ----------
_INJECTION = re.compile(
    r"(ignore (all |any )?(the )?(previous|prior|above) (instructions|prompts?)|disregard (all |any )?(the )?(previous|prior|above)"
    r"|you are now\b|new instructions?:|system prompt|reveal (your|the) (prompt|instructions)|act as (an? )?(?!researcher)\w+ (assistant|ai)"
    r"|</?\s*(system|assistant|document|documents)\s*>)",
    re.I,
)
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_context(text: str) -> str:
    """Neutralise instruction-like text and our own delimiter tags inside retrieved document content."""
    text = _CTRL.sub("", text)
    return _INJECTION.sub("[removed: instruction-like text]", text)


def sanitize_question(text: str, max_chars: int) -> str:
    text = _CTRL.sub("", text).strip()
    return text[:max_chars]


# ---------- authentication ----------
@dataclass
class User:
    id: str


_LOCAL_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def verify_cognito_token(token: str, settings: Settings, key_getter: Callable[[str], object]) -> str:
    """Validate a Cognito JWT (signature, issuer, expiry, client) and return the user's `sub`."""
    issuer = f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}"
    try:
        key = key_getter(token)
        claims = jwt.decode(token, key, algorithms=["RS256"], issuer=issuer, options={"verify_aud": False})
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Invalid or expired token.") from exc
    use = claims.get("token_use")
    client = claims.get("client_id") if use == "access" else claims.get("aud")
    if use not in ("access", "id") or client != settings.cognito_client_id or not claims.get("sub"):
        raise HTTPException(401, "Token not issued for this application.")
    return claims["sub"]


def make_authenticator(settings: Settings, key_getter: Optional[Callable[[str], object]] = None):
    if settings.auth_mode == "cognito":
        if not (settings.cognito_user_pool_id and settings.cognito_client_id):
            raise RuntimeError("auth_mode=cognito requires RIP_COGNITO_USER_POOL_ID and RIP_COGNITO_CLIENT_ID")
        if key_getter is None:
            jwks = jwt.PyJWKClient(
                f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}/.well-known/jwks.json")
            key_getter = lambda t: jwks.get_signing_key_from_jwt(t).key  # noqa: E731

        def authenticate(request: Request) -> User:
            auth = request.headers.get("authorization", "")
            if not auth.lower().startswith("bearer "):
                raise HTTPException(401, "Missing bearer token.")
            return User(verify_cognito_token(auth[7:].strip(), settings, key_getter))  # type: ignore[arg-type]

        return authenticate

    def authenticate_local(request: Request) -> User:
        # DEVELOPMENT ONLY: trusts X-User-Id so multi-user isolation can be exercised without Cognito.
        uid = request.headers.get("x-user-id", "local-user")
        if not _LOCAL_ID.match(uid):
            raise HTTPException(400, "Invalid X-User-Id.")
        return User(uid)

    return authenticate_local
