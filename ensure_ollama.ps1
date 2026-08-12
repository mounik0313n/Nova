# Ensure Ollama is available and a model is pulled. Attempts to start Ollama daemon if CLI exists.
param(
  [string]$Model = 'llama2'
)

function Test-OllamaApi {
  try {
    $resp = Invoke-WebRequest -Uri 'http://127.0.0.1:11434/' -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
    return $true
  } catch {
    return $false
  }
}

if (Test-OllamaApi) {
  Write-Host 'Ollama API reachable at http://127.0.0.1:11434'
  exit 0
}

# If CLI present, try to pull model and start daemon
try {
  $ollama = (Get-Command ollama -ErrorAction Stop)
} catch {
  Write-Warning 'Ollama CLI not found. Please install Ollama and start the daemon manually: https://ollama.com/docs/installation'
  exit 1
}

Write-Host 'Ollama CLI found. Ensuring model is available...'
try {
  & ollama pull $Model
} catch {
  Write-Warning 'Failed to pull model via `ollama pull`. Continue to try starting the daemon.'
}

Write-Host 'Attempting to start Ollama daemon in background...'
try {
  Start-Process -FilePath ollama -ArgumentList 'daemon' -NoNewWindow -PassThru | Out-Null
  Start-Sleep -Seconds 2
  if (Test-OllamaApi) { Write-Host 'Ollama daemon started.'; exit 0 }
} catch {
  Write-Warning 'Failed to start Ollama daemon automatically. Please start it manually (ollama daemon) and re-run.'
  exit 1
}
