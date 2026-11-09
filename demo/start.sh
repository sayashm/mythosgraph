#!/bin/sh
set -eu
if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "OPENAI_API_KEY is missing. Set it in the local .env file." >&2
  exit 1
fi
if [ -z "${MYTHOSGRAPH_MODEL:-}" ]; then
  echo "MYTHOSGRAPH_MODEL is missing. Set it in the local .env file." >&2
  exit 1
fi
python scripts/demo_index.py
exec uvicorn mythosgraph.api.app:app --host 0.0.0.0 --port 8000 --workers 1
