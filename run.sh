#!/usr/bin/env bash
set -euo pipefail

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -r requirements.txt

if [ -f .env ]; then
  set -o allexport
  source .env
  set +o allexport
fi

## Ensure Ollama (best-effort)
MODEL=${OLLAMA_MODEL:-llama2}
if [ -x ./ensure_ollama.sh ]; then
  ./ensure_ollama.sh "$MODEL" || echo "ensure_ollama failed; make sure Ollama daemon is running"
elif command -v ollama >/dev/null 2>&1; then
  # fallback to invoking helper if present via path
  if [ -f ./ensure_ollama.sh ]; then ./ensure_ollama.sh "$MODEL" || true; fi
else
  echo "ollama CLI not found; please install Ollama if you want local model support" >&2
fi

python chatbot.py
