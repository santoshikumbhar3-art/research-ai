# API

Interactive docs: `http://localhost:8000/docs` (OpenAPI). Auth: `Authorization: Bearer <Cognito access token>` (cognito mode) or optional `X-User-Id` (local mode).

| Method | Path | Notes |
|---|---|---|
| GET | `/api/health` | no auth |
| GET | `/api/stats` | counts + mode |
| POST | `/api/documents` | multipart `file` (PDF). `202`, status `processing` → `ready`/`failed` |
| GET | `/api/documents`, `/api/documents/{id}` | status, pages, chunks |
| DELETE | `/api/documents/{id}` | removes file, vectors, metadata |
| POST | `/api/chat` | `{question, conversation_id?, document_ids?}` → `{answer, supported, citations[{n,filename,page,snippet,score}], rewritten_query, latency}` |
| GET | `/api/conversations`, `/api/conversations/{id}` | history |
| DELETE | `/api/conversations/{id}` | |

Errors: 400/413/415 upload validation, 401 auth, 404 not found (also returned for other users' resources), 422 validation.
