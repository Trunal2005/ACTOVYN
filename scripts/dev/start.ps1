param([ValidateSet('frontend', 'backend', 'ollama')][string]$Service)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
if ($Service -eq 'backend') {
    Push-Location (Join-Path $root 'backend')
    try { & ./.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 }
    finally { Pop-Location }
} elseif ($Service -eq 'frontend') {
    Push-Location (Join-Path $root 'frontend')
    try { npm run dev }
    finally { Pop-Location }
} elseif ($Service -eq 'ollama') {
    $env:OLLAMA_HOST = '127.0.0.1:11435'
    $env:OLLAMA_NO_CLOUD = '1'
    $env:OLLAMA_NUM_PARALLEL = '1'
    $env:OLLAMA_MAX_LOADED_MODELS = '1'
    $env:OLLAMA_KEEP_ALIVE = '30s'
    $env:OLLAMA_CONTEXT_LENGTH = '2048'
    ollama serve
} else {
    throw 'Run with -Service frontend, -Service backend, or -Service ollama.'
}
