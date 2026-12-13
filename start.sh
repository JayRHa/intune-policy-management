#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export BACKEND_PORT="${BACKEND_PORT:-8000}"
if ! [[ "$BACKEND_PORT" =~ ^[1-9][0-9]{0,4}$ ]] || (( BACKEND_PORT > 65535 )); then
  echo 'BACKEND_PORT must be between 1 and 65535.' >&2
  exit 1
fi
if [[ ! -x backend/venv/bin/uvicorn || ! -d frontend/node_modules ]]; then
  echo 'Install backend/requirements.txt in backend/venv and run npm ci in frontend first.' >&2
  exit 1
fi
(cd backend && exec venv/bin/uvicorn main:app --host 127.0.0.1 --reload --port "$BACKEND_PORT") &
backend=$!
trap 'kill "$backend" 2>/dev/null || true' EXIT
echo "Backend at http://127.0.0.1:$BACKEND_PORT"
cd frontend
npm run dev -- --host 127.0.0.1
