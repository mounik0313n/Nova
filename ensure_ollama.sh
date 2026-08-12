#!/usr/bin/env bash
set -euo pipefail
MODEL=${1:-llama2}

is_up(){
  if curl -sSf --max-time 2 http://127.0.0.1:11434/ >/dev/null 2>&1; then
    return 0
  fi
  return 1
}

if is_up; then
  echo "Ollama API reachable"
  exit 0
fi

if ! command -v ollama >/dev/null 2>&1; then
  echo "ollama CLI not found. Install from https://ollama.com/docs/installation" >&2
  exit 1
fi

echo "Pulling model $MODEL (if missing)..."
ollama pull "$MODEL" || echo "pull failed or model already present"

echo "Attempting to start Ollama daemon in background..."
if ollama daemon &>/dev/null & then
  sleep 2
  if is_up; then echo "Ollama daemon started"; exit 0; fi
fi

echo "Could not start Ollama daemon automatically. Please run 'ollama daemon' or start the Ollama service manually." >&2
exit 1
