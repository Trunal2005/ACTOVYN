# Helpers shared by the local release launcher and stop command.
$ErrorActionPreference = 'Stop'
$ActovynRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$ActovynRun = Join-Path $ActovynRoot '.actovyn-run'
$ActovynState = Join-Path $ActovynRun 'owned.json'

function Open-ActovynLock {
    [IO.Directory]::CreateDirectory($ActovynRun) | Out-Null
    try { [IO.File]::Open((Join-Path $ActovynRun 'launcher.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
    catch { throw 'Another ACTOVYN start or stop command is running.' }
}

function Read-ActovynState {
    if (Test-Path -LiteralPath $ActovynState) {
        return Get-Content -LiteralPath $ActovynState -Raw | ConvertFrom-Json -AsHashtable
    }
    return @{}
}

function Save-ActovynState($State) {
    $tempFile = "$ActovynState.next"
    $State | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $tempFile -Encoding utf8
    [IO.File]::Move($tempFile, $ActovynState, $true)
}

function Get-ActovynListener([int]$Port) {
    $connections = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
    if (!$connections.Count) { return }
    if ($connections.Count -ne 1 -or $connections[0].LocalAddress -ne '127.0.0.1') {
        throw "Port $Port has an unexpected listener. ACTOVYN requires IPv4 loopback."
    }
    return Get-CimInstance Win32_Process -Filter "ProcessId = $($connections[0].OwningProcess)"
}

function Save-ActovynOwner($State, [string]$Service, [int]$Port, $Spawned, [string]$StopSignal) {
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        $listener = Get-ActovynListener $Port
        if ($listener) {
            if ($listener.ProcessId -ne $Spawned.Id -and $listener.ParentProcessId -ne $Spawned.Id) {
                throw "A different application started listening on port $Port."
            }
            $State[$Service] = @{
                port = $Port
                id = $listener.ProcessId
                createdTicks = $listener.CreationDate.ToUniversalTime().Ticks
                command = $listener.CommandLine
                stopSignal = $StopSignal
            }
            Save-ActovynState $State
            return
        }
        if ($Spawned.HasExited) { break }
        Start-Sleep -Milliseconds 350
    }
    throw "$Service did not listen on port $Port. Review the logs in $ActovynRun."
}


function Invoke-ActovynNative([string]$Executable) {
    & $Executable @args
    if ($LASTEXITCODE -ne 0) { throw "$(Split-Path $Executable -Leaf) failed with exit code $LASTEXITCODE." }
}

function Get-ActovynEnvironment {
    $chosen = @{}
    $file = Join-Path $ActovynRun 'paths.json'
    $configured = if (Test-Path -LiteralPath $file) {
        Get-Content -LiteralPath $file -Raw | ConvertFrom-Json -AsHashtable
    } else { @{} }
    foreach ($name in @('ACTOVYN_KNOWLEDGE_DIR','ACTOVYN_SPEECH_HOME','ACTOVYN_OCR_HOME','ACTOVYN_DEMO_MEDIA_DIR')) {
        $value = [Environment]::GetEnvironmentVariable($name,'Process')
        if (!$value) { $value = $configured[$name] }
        if ($value) {
            if ($value -isnot [string] -or ![IO.Path]::IsPathFullyQualified($value) -or $value.StartsWith('\\')) {
                throw "$name must be an absolute local directory."
            }
            $chosen[$name] = [IO.Path]::GetFullPath($value)
        }
    }
    return $chosen
}

function Test-ActovynOwner($Owner, $Listener) {
    if (!$Owner -or !$Listener) { return $false }
    $ticks = if ($Owner.createdTicks) { [long]$Owner.createdTicks } elseif ($Owner.created) {
        ([datetimeoffset]$Owner.created).UtcTicks
    } else { 0 }
    return ($Owner.id -eq $Listener.ProcessId -and
        $ticks -eq $Listener.CreationDate.ToUniversalTime().Ticks -and
        $Owner.command -ceq $Listener.CommandLine)
}

function Get-ActovynJson([string]$Url) {
    Invoke-RestMethod $Url -TimeoutSec 7 -NoProxy -MaximumRedirection 0
}
