# PowerShell helper to create venv, install deps, set env vars, and run the app
param(
  [switch]$Install = $true,
  [switch]$Run = $true
)

if(-not (Test-Path -Path .venv)){
  python -m venv .venv
}

# Activate venv for this session
& .\.venv\Scripts\Activate.ps1

if($Install){
  pip install -r requirements.txt
}

# Load .env if present
if(Test-Path .env){
  Get-Content .env | ForEach-Object {
    if($_ -and -not $_.StartsWith('#')){
      $p = $_ -split '=',2
      if($p.Length -eq 2){ [System.Environment]::SetEnvironmentVariable($p[0].Trim(), $p[1].Trim(), 'Process') }
    }
  }
}

# Ensure Ollama is running (best-effort)
try{
  $model = $env:OLLAMA_MODEL
  if(-not $model -or $model -eq ''){ $model = 'llama2' }
  if(Test-Path .\ensure_ollama.ps1){ & .\ensure_ollama.ps1 -Model $model } else { Write-Verbose 'ensure_ollama.ps1 not found; skipping auto-ensure' }
}catch{
  Write-Warning 'ensure_ollama failed or not present; continuing — make sure Ollama daemon is running.'
}

if($Run){
  python chatbot.py
}
