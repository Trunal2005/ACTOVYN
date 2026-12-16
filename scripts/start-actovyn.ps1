#Requires -Version 7.4
param([switch]$OpenWorkspace)
. (Join-Path $PSScriptRoot 'local-processes.ps1')
$lock = Open-ActovynLock
try {
    $venv = Join-Path $ActovynRoot 'backend/.venv/Scripts/python.exe'
    $launcher = Join-Path $PSScriptRoot 'serve_actovyn.py'
    $dist = Join-Path $ActovynRoot 'frontend/dist/index.html'
    if (!(Test-Path -LiteralPath $venv)) { throw 'Set up backend/.venv using the instructions in README.md.' }
    if (!(Test-Path -LiteralPath $dist)) { throw 'Run npm run build in frontend before starting the production workspace.' }
    $state = Read-ActovynState
    $localBase = 'http://127.0.0.1:8000'
    if (Get-ActovynListener 8000) {
        try { $site = Invoke-RestMethod "$localBase/release/status" -TimeoutSec 3 -NoProxy -MaximumRedirection 0 }
        catch { throw 'Port 8000 is in use by another service or the ACTOVYN development backend. Stop that service separately before starting production.' }
        if ($site.product -ne 'ACTOVYN' -or $site.frontend -ne 'production') { throw 'Port 8000 is occupied by a different service.' }
    }
    $modelHost = Get-ActovynListener 11435
    if ($modelHost) {
        if ($modelHost.Name -ne 'ollama.exe' -or $modelHost.CommandLine -notmatch '(?i)\bserve\b') {
            throw 'Port 11435 is occupied by another service.'
        }
    } else {
        $ollama = Get-Command ollama.exe -ErrorAction SilentlyContinue
        if ($ollama) {
            $worker = Start-Process -FilePath $ollama.Source -ArgumentList 'serve' -WindowStyle Hidden -PassThru -Environment @{
                OLLAMA_HOST='127.0.0.1:11435'; OLLAMA_NO_CLOUD='1'; OLLAMA_NUM_PARALLEL='1'
                OLLAMA_MAX_LOADED_MODELS='1'; OLLAMA_KEEP_ALIVE='30s'; OLLAMA_CONTEXT_LENGTH='2048'
            } -RedirectStandardOutput (Join-Path $ActovynRun 'ollama.log') -RedirectStandardError (Join-Path $ActovynRun 'ollama-error.log')
            Save-ActovynOwner $state 'model' 11435 $worker
        } else { Write-Warning 'Ollama is unavailable. Direct workflows can still run. See README.md for optional local AI setup.' }
    }
    if (!(Get-ActovynListener 8000)) {
        $stopSignal = "stop-$([guid]::NewGuid().ToString('N')).signal"
        $worker = Start-Process -FilePath $venv -ArgumentList ('"{0}" --stop-file "{1}"' -f $launcher, (Join-Path $ActovynRun $stopSignal)) -WindowStyle Hidden -PassThru `
            -WorkingDirectory (Join-Path $ActovynRoot 'backend') `
            -RedirectStandardOutput (Join-Path $ActovynRun 'release.log') -RedirectStandardError (Join-Path $ActovynRun 'release-error.log')
        Save-ActovynOwner $state 'release' 8000 $worker $stopSignal
    }
    $health = Invoke-RestMethod "$localBase/api/v1/health" -TimeoutSec 7 -NoProxy -MaximumRedirection 0
    $site = Invoke-RestMethod "$localBase/release/status" -TimeoutSec 7 -NoProxy -MaximumRedirection 0
    if ($health.status -ne 'ok' -or $site.frontend -ne 'production') { throw 'ACTOVYN production readiness failed.' }
    $planner = Invoke-RestMethod "$localBase/api/v1/planner/status" -TimeoutSec 7 -NoProxy -MaximumRedirection 0
    if (!$planner.model_ready) { Write-Warning 'The pinned default model is unavailable. Direct local tools remain available.' }
    Write-Output "Workspace  $localBase/workspace"
    Write-Output "API docs   $localBase/docs"
    if ($OpenWorkspace) { Start-Process "$localBase/workspace" }
} finally { $lock.Dispose() }
