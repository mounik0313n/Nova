# Nova – local LLM chat

A small Flask web app that streams chat replies from a local [Ollama](https://ollama.com) model, with an optional
Google Gemini backend, SQLite message history and an animated Three.js background.

## Why

To have a private chat UI that runs fully on your own machine (no API key, no data leaving the laptop) and can switch
to a hosted model when one is configured. It is also a small testbed for token streaming from an LLM to a browser.

## Features that exist in the code

- **Streaming replies** – `POST /api/stream` relays Ollama's `/api/generate` stream to the browser chunk by chunk;
  `static/js/chat.js` reads it with `ReadableStream` and renders it as it arrives.
- **Engine switch** in the UI: Ollama (local) or Gemini. The Gemini path calls the official `generateContent` REST API
  when `GEMINI_API_KEY` is set; `GEMINI_API_URL` can point it at any other HTTP endpoint instead.
- **Fallbacks** – if Ollama is not reachable, the server returns a full reply from the next available engine
  (and finally an `Echo:` reply) and simulates typing.
- **Reply cap** – `MAX_REPLY_CHARS` (default 800) truncates long answers.
- **History** – every user and assistant message is stored in `chat.db` (SQLite); `GET /api/history` returns the last 50.
- **Run helpers** – `run.ps1`, `run.sh`, `start.bat` create a virtualenv, install dependencies, load `.env`, and call
  `ensure_ollama.*`, which pulls the model and starts `ollama serve` if the API is not up.
- **Thin clients (scaffolds only)** – `electron/` opens the web UI in an Electron window (`START_URL`);
  `mobile/` is a Capacitor WebView wrapper. Neither has been packaged or released.

## Stack

Python 3, Flask, requests, SQLite, Ollama HTTP API, Gemini REST API; vanilla JS, Three.js r152 (CDN); Electron and Capacitor scaffolds.

## Run locally

```bash
# 1. Install Ollama and pull a small model
ollama pull llama3.2
# 2. Start the app
git clone https://github.com/mounik0313n/Nova.git
cd Nova
cp .env.example .env          # set OLLAMA_MODEL=llama3.2 (the code defaults to llama2)
./run.sh                      # Windows: .\run.ps1   or   start.bat
# or manually:
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python chatbot.py
```

Open http://localhost:5000. To use Gemini, set `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`) in `.env` and pick
"Gemini" in the engine menu.

## Project structure

```
chatbot.py            Flask app: /, /api/chat, /api/stream, /api/history; Ollama and Gemini callers
templates/index.html  chat page
static/js/chat.js     streaming client
static/js/three-scene.js  particle background, pulses when a reply finishes
static/css/style.css
ensure_ollama.ps1/.sh, run.ps1/.sh, start.bat   setup helpers
electron/, mobile/    thin-client scaffolds
```

## Status and limitations

- Personal project, single user: one global history table, no accounts, no conversation memory
  (each prompt is sent to the model on its own, without earlier turns).
- The Flask development server is used (`debug=True`, bound to `0.0.0.0`); do not expose it to a network as is.
- No tests. The model calls were checked with mocked HTTP responses only.
- The model name typed in the UI is used for streaming, but the non-streaming fallback uses `OLLAMA_MODEL` from the environment.
