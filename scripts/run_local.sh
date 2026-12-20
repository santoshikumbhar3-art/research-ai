#!/usr/bin/env bash
# Starts backend (http://localhost:8000, docs at /docs) and frontend (http://localhost:5173) in local mode. No AWS needed.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d backend/.venv ] || python3 -m venv backend/.venv
backend/.venv/bin/pip install -q -r backend/requirements.txt
[ -d frontend/node_modules ] || (cd frontend && npm install --no-audit --no-fund)
trap 'kill 0' EXIT
(cd backend && RIP_MODE=local .venv/bin/uvicorn app.main:app_factory --factory --reload --port 8000) &
(cd frontend && npm run dev) &
wait
