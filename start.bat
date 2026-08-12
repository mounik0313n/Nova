@echo off
REM Windows CMD helper to create venv, install deps, and run the app
if not exist .venv (
  python -m venv .venv
)

call .venv\Scripts\activate.bat
pip install -r requirements.txt

if exist .env (
  for /f "usebackq tokens=1* delims==" %%A in (".env") do (
    set %%A=%%B
  )
)

REM Attempt best-effort ensure_ollama
if exist ensure_ollama.ps1 (
  powershell -NoProfile -ExecutionPolicy Bypass -File ensure_ollama.ps1 %OLLAMA_MODEL%
)

python chatbot.py
