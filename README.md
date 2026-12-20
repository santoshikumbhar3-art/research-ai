# AI Research Intelligence Platform

Upload PDF research papers, ask questions across them, and get answers that cite the file and page — or an explicit refusal when the documents don't support an answer.

**Status (read this first)**
- Runs fully **locally with no AWS account** (`RIP_MODE=local`) using a lexical hashing embedder and an *extractive* answerer. This proves the pipeline, API, UI and security logic — it is **not** generative AI quality.
- The AWS path (Bedrock embeddings + LLM, S3, S3 Vectors, Cognito) is **implemented and unit-tested only against mocks. It has never been run against real AWS.** See `docs/AWS_DEPLOYMENT.md`.
- Nothing has been deployed. There is no live URL.

## Architecture

```mermaid
flowchart LR
  UI[React + Vite + Tailwind] -->|HTTPS, Bearer JWT| API[FastAPI]
  API --> AUTH{Auth}
  AUTH -->|local| DEV[X-User-Id dev header]
  AUTH -->|cognito| COG[Amazon Cognito JWKS]
  API --> PIPE[RAG pipeline]
  PIPE --> FS[(Files: local disk / S3)]
  PIPE --> EMB[Embedder: hashing / Bedrock Titan v2]
  PIPE --> VS[(Vectors: SQLite / S3 Vectors)]
  PIPE --> LLM[Answerer: extractive / Bedrock Converse]
  API --> DB[(SQLite: documents, chats)]
```

Ingestion: validate upload → store → extract text per page (pypdf) → sentence-aware chunking (never crosses pages, so page numbers are exact) → embed → index with `user_id`/`doc_id` metadata.

Answering: rewrite follow-up using history → embed → vector search **filtered by user** (and optional documents) → lexical rerank → support check (score threshold) → generate with numbered, sanitised, delimited context → require citations → otherwise refuse.

## Run locally (no AWS)

Requirements: Python 3.11+, Node 20+.

```bash
./scripts/run_local.sh        # backend :8000 (API docs at /docs), frontend :5173
```
Open http://localhost:5173, upload a text-based PDF on **Documents**, then ask on **Chat**.

Manual equivalent:
```bash
cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
uvicorn app.main:app_factory --factory --reload --port 8000
# second terminal
cd frontend && npm install && npm run dev
```
Docker (untested by the author — Docker was unavailable): `docker compose up --build` → http://localhost:8080

## Tests and evaluation
```bash
./scripts/run_tests.sh
```
| Suite | Location | Hits real AWS? |
|---|---|---|
| Unit + API + security | `backend/tests/unit` | No |
| Mocked AWS adapters (request shapes, filters) | `backend/tests/mocked_aws` | No — MagicMock only |
| Real AWS smoke tests | `backend/tests/integration_aws` | Yes; skipped unless `RUN_AWS_INTEGRATION=1`; **never run** |
| RAG evaluation | `backend/eval` → `docs/EVALUATION.md` | local stand-ins only |

## Layout
```
backend/app/        FastAPI app, config, auth/security, db, storage
backend/app/rag/    pdf, chunking, embeddings, vectorstore, rerank, llm
backend/tests/      unit, mocked_aws, integration_aws
backend/eval/       corpus, metrics harness, results/
frontend/src/       React UI (Dashboard, Documents, Chat, Login)
infra/template.yaml CloudFormation (S3, S3 Vectors, Cognito, IAM, ECR, App Runner, CloudFront, Budget)
scripts/            run_local, run_tests, check_aws (read-only), deploy_aws (guarded)
docs/               AWS_DEPLOYMENT, SECURITY, API, EVALUATION
```

## Known limitations
- Bedrock **Knowledge Bases** are not used; the pipeline calls Bedrock Runtime + S3 Vectors directly (more control, more code). The Bedrock Rerank API is not used; reranking is lexical.
- Metadata (documents, chats) is SQLite. On App Runner the disk is ephemeral, so **metadata would be lost on redeploy** while S3/S3 Vectors data persists. A DynamoDB store is needed before real use.
- Scanned PDFs (no text layer) are rejected; there is no OCR.
- Ingestion runs in a FastAPI background task, not a durable queue.
- No rate limiting, no sign-up flow, no password-change flow (admin-created Cognito users only), no refresh-token handling in the UI.
- The UI was type-checked and built but not exercised in a browser by the author.
