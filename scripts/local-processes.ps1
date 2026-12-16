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
