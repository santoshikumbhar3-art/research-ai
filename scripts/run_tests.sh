#!/usr/bin/env bash
# Runs backend tests (unit + mocked AWS), the local evaluation, the CFN linter and the frontend build. Real-AWS tests are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d backend/.venv ] || python3 -m venv backend/.venv
backend/.venv/bin/pip install -q -r backend/requirements-dev.txt
(cd backend && .venv/bin/python -m pytest -q)
(cd backend && .venv/bin/python -m eval.run --mode local >/dev/null && echo "eval written to backend/eval/results/")
(cd backend && .venv/bin/cfn-lint ../infra/template.yaml || true)
(cd frontend && npm ci --no-audit --no-fund && npm run build)
