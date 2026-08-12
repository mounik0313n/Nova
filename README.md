# Futuristic Minimal Chatbot (Flask + local Ollama-ready)

A minimalist, futuristic chat UI (web + thin clients) with local Ollama model support.

This repository contains:
- `chatbot.py` — Flask backend with `/api/chat`, `/api/stream`, and SQLite history.
- `templates/` and `static/` — web UI (Three.js cinematic background + streaming UI).
- `ensure_ollama.*` — helpers to check/pull/start a local Ollama daemon.
- `run.ps1`, `run.sh`, `start.bat` — cross-platform run helpers.
- `electron/` — thin Electron client to build an EXE that loads the hosted UI.
- `mobile/` — Capacitor WebView wrapper scaffold for Android APK builds.

Quick start (Windows PowerShell)

1) Create and activate a virtual environment and install Python deps:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) (Optional) Configure `.env` by copying `.env.example` and editing values:

```powershell
copy .env.example .env
# then edit .env to set OLLAMA_MODEL, USE_OLLAMA, etc.
```

3) Start the app (the `run.ps1` helper will try to ensure Ollama is present and start it):

```powershell
.\run.ps1
```

Or run directly:

```powershell
python chatbot.py
```

Quick start (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./run.sh
```

Notes about Ollama and models
- This project prefers a local Ollama instance for low-latency local inference. By default the code will attempt to use Ollama if `USE_OLLAMA` is unset or set truthy. Default model name is `llama2` unless you override `OLLAMA_MODEL` in `.env`.
- The included helpers `ensure_ollama.ps1` and `ensure_ollama.sh` perform a best-effort check: they look for the `ollama` CLI, attempt a `ollama pull <model>`, and try to start `ollama daemon` in background. These helpers do not install Ollama for you — follow Ollama's official install instructions: https://ollama.com/docs/installation
 - The included helpers `ensure_ollama.ps1` and `ensure_ollama.sh` perform a best-effort check: they look for the `ollama` CLI, attempt a `ollama pull <model>`, and try to start `ollama daemon` in background. These helpers do not install Ollama for you — follow Ollama's official install instructions: https://ollama.com/docs/installation
- Pull a compact model to keep downloads fast. Recommended small/faster models (examples): `vicuna-7b`, other community small LLMs compatible with Ollama. Replace `llama2` in `.env` if you prefer another.

Run helpers
- `run.ps1` (Windows PowerShell): creates venv (if missing), installs Python dependencies, loads `.env`, runs `ensure_ollama.ps1` (if present) and starts the Flask app.
- `run.sh` (macOS/Linux): same behavior for POSIX systems.
- `start.bat` (CMD): batch wrapper for Windows.

How the model caller works
- `call_model()` in `chatbot.py` chooses models in this order:
	1. If `USE_OLLAMA` is truthy (or unset), call local Ollama via `OLLAMA_URL` / `OLLAMA_MODEL`.
	2. Otherwise try Gemini if configured (via `GEMINI_API_URL` + `GEMINI_API_KEY`).
	3. If both fail, fall back to a safe echo for local testing.

Electron (Windows EXE) — thin client

The `electron/` folder contains a minimal Electron app that opens a BrowserWindow pointing to your hosted app.

Development (on a machine with Node.js):

```bash
cd electron
npm install
START_URL=http://localhost:5000 npm run start
```

Build (produce a distributable EXE):

```bash
cd electron
npm install
npm run dist
```

Set `START_URL` to your hosted Render URL before packaging so the EXE loads the hosted web UI.

Mobile (Android APK) — thin WebView wrapper

The `mobile/` folder contains a minimal Capacitor scaffold with a simple `iframe` WebView that loads the hosted app.

Quick steps (requires Android SDK + JDK):

```bash
cd mobile
npm install
npx @capacitor/cli create app com.nova.chatbot Nova --webDir=www
npx cap add android
npx cap open android
# build a release APK in Android Studio
```

Hosting guidance (Render or other hosts)
- If you want to host the Flask backend on Render, note: Render cannot easily run Ollama and heavy LLM models on the same service unless you have appropriate hardware (GPU/large RAM). Recommended patterns:
	- Host only the Flask web UI/API on Render (no Ollama). Configure `START_URL` to your Render URL in the Electron/mobile clients.
	- Run Ollama on a separate machine (your server or local machine) and point `OLLAMA_URL` accordingly.
- To host the Flask app on Render as a web service, point Render to this GitHub repo and use a start command similar to:

	Build Command (Render):
	```bash
	pip install -r requirements.txt
	```

	Start Command (Render):
	```bash
	python chatbot.py
	```

	(If your Render plan supports background processes and you want Ollama there, ensure Ollama is installed and you have enough resources.)

Packaging and GitHub releases
- Electron EXE: build locally or via GitHub Actions using `electron-builder`. The `electron/` folder contains `package.json` and build scripts.
- Mobile APK: use Capacitor + Android Studio to create a signed APK and upload it to GitHub Releases.
- I can add GitHub Actions workflows to automate building and publishing these artifacts — tell me if you want that.

Security and secrets
- Never commit API keys or model files to the repository.
- Use `.env` (ignored by git) to store `GEMINI_API_KEY`, `OLLAMA_URL`, `OLLAMA_MODEL`, and `USE_OLLAMA` during development.

Troubleshooting
- If the web UI loads but chat responses show `Echo:` or errors, verify:
	- Ollama daemon is running (`ollama daemon`) and reachable at `http://127.0.0.1:11434` (or set `OLLAMA_URL`).
	- The desired model is pulled: `ollama pull <model>`.
	- Check logs in the running terminal where `run.ps1`/`python chatbot.py` is executing.
- If streaming appears buffered or arrives only at the end, check browser devtools Network tab and confirm `/api/stream` is returning chunked responses. The dev server sometimes buffers; run in production WSGI (gunicorn/uvicorn) for more consistent streaming behavior.

Developer notes
- The `three-scene.js` background exposes `window.scenePulse(amt)` so message events can trigger visual pulses.
- The simulated streaming implementation yields chunked text; when integrating a token-streaming API (Ollama streaming) we can stream token-by-token to sync visuals.

Want automation or CI?
- I can add GitHub Actions to build Electron EXE and produce a release artifact, and/or workflows to build the web app and deploy to Render automatically. Tell me which CI provider and whether you want releases pushed to GitHub Releases or a container registry.

Contact / Next steps
- If you want a fully automated release pipeline (EXE + APK), say so and confirm your preferred model and whether you want the clients to be thin (recommended) or include local models (not recommended — very large). 


Using Ollama (local LLM)
1. Install Ollama: follow instructions at https://ollama.com/docs/installation for your OS.
2. Start the Ollama daemon locally.
3. Pull or prepare a model, for example:

```powershell
ollama pull llama2
```

4. Configure environment variables (copy `.env.example` to `.env`):

```
USE_OLLAMA=1
OLLAMA_MODEL=llama2
OLLAMA_URL=http://127.0.0.1:11434/api/generate
```

5. Run the app and chat — the app will call the local Ollama model for responses.
The provided run helpers (`run.ps1`, `run.sh`, `start.bat`) will attempt a best-effort check/pull/start of Ollama before launching the Flask app. By default they will try to pull and use the `llama2` model (unless you set `OLLAMA_MODEL` in `.env`). If the helper cannot start Ollama automatically you will be prompted to start the Ollama daemon manually.

If you want, I can further automate model pulling or add a one-click installer for Ollama if you confirm your OS and preferences.

Reply length control
- Set `MAX_REPLY_CHARS` in your `.env` to limit maximum characters the server will return for a single reply (default: `800`). This helps keep answers concise for quick demos and thin clients.
