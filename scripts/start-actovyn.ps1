#Requires -Version 7.4
param([switch]$OpenWorkspace,[switch]$Demo)
. (Join-Path $PSScriptRoot 'local-processes.ps1')
$lock = Open-ActovynLock
try {
    $venv = Join-Path $ActovynRoot 'backend/.venv/Scripts/python.exe'
    $launcher = Join-Path $PSScriptRoot 'serve_actovyn.py'
    if (!(Test-Path -LiteralPath $venv -PathType Leaf)) { throw 'Double-click SETUP_ACTOVYN.cmd to create the backend environment.' }
    Invoke-ActovynNative $venv (Join-Path $PSScriptRoot 'check_actovyn.py') --preflight
    $port = if ($Demo) { 8013 } else { 8000 }
    $key = if ($Demo) { 'demo' } else { 'release' }
    $state = Read-ActovynState
    $localBase = "http://127.0.0.1:$port"
    $listener = Get-ActovynListener $port
    if ($listener -and !(Test-ActovynOwner $state[$key] $listener)) {
        throw "Port $port is in use by an application this checkout does not own. Stop it from its original launcher or terminal."
    }
    $childEnv = Get-ActovynEnvironment
    $modelHost = Get-ActovynListener 11435
    if ($modelHost) {
        if ($modelHost.Name -ne 'ollama.exe' -or $modelHost.CommandLine -notmatch '(?i)\bserve\b') {
            Write-Warning 'Port 11435 belongs to another process. Pinned local models may be unavailable.'
        }
    } else {
        $ollama = Get-Command ollama.exe -ErrorAction SilentlyContinue
        if ($ollama) {
            try {
                $worker = Start-Process -FilePath $ollama.Source -ArgumentList 'serve' -WindowStyle Hidden -PassThru -Environment @{
                    OLLAMA_HOST='127.0.0.1:11435'; OLLAMA_NO_CLOUD='1'; OLLAMA_NUM_PARALLEL='1'
                    OLLAMA_MAX_LOADED_MODELS='1'; OLLAMA_KEEP_ALIVE='30s'; OLLAMA_CONTEXT_LENGTH='2048'
                } -RedirectStandardOutput (Join-Path $ActovynRun 'ollama.log') -RedirectStandardError (Join-Path $ActovynRun 'ollama-error.log')
                Save-ActovynOwner $state 'model' 11435 $worker
            } catch { Write-Warning "Optional Ollama could not start. $($_.Exception.Message)" }
        } else { Write-Warning 'Ollama is unavailable. Direct workflows can still run. See README.md for optional local AI setup.' }
    }
    if (!$listener) {
        $stopSignal = "stop-$([guid]::NewGuid().ToString('N')).signal"
        $arguments = '"{0}" --port {1} --stop-file "{2}"' -f $launcher,$port,(Join-Path $ActovynRun $stopSignal)
        if ($Demo) { $arguments += ' --synthetic-demo' }
        $spawn = @{
            FilePath=$venv; ArgumentList=$arguments; WindowStyle='Hidden'; PassThru=$true
            Environment=$childEnv; WorkingDirectory=(Join-Path $ActovynRoot 'backend')
            RedirectStandardOutput=(Join-Path $ActovynRun "$key.log")
            RedirectStandardError=(Join-Path $ActovynRun "$key-error.log")
        }
        $worker = Start-Process @spawn
        Save-ActovynOwner $state $key $port $worker $stopSignal
    }
    $health = Get-ActovynJson "$localBase/api/v1/health"
    $site = Get-ActovynJson "$localBase/release/status"
    if ($health.status -ne 'ok' -or $site.frontend -ne 'production' -or [bool]$site.synthetic_demo -ne $Demo.IsPresent) { throw 'ACTOVYN production readiness failed.' }
    $planner = Get-ActovynJson "$localBase/api/v1/planner/status"
    if (!$planner.model_ready) { Write-Warning 'The pinned default model is unavailable. Direct local tools remain available.' }
    $workspace = "$localBase/workspace"
    if ($Demo) {
        $receipt = Join-Path $ActovynRun 'demo-knowledge/fixture-receipt.json'
        Invoke-ActovynNative $venv (Join-Path $PSScriptRoot 'initialize_demo.py') --receipt $receipt
        $workspace = "$localBase/workspace/documents"
        Write-Output 'Synthetic demonstration uses a separate local store. Select the synthetic dispatch desk collection.'
    }
    Write-Output "Workspace  $workspace"
    Write-Output "API docs   $localBase/docs"
    if ($OpenWorkspace -and !$env:ACTOVYN_NO_BROWSER) { Start-Process $workspace }
} finally { $lock.Dispose() }
