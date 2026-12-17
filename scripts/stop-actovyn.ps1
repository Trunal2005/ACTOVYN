#Requires -Version 7.4
param([switch]$Demo)
. (Join-Path $PSScriptRoot 'local-processes.ps1')
$lock = Open-ActovynLock
try {
    $state = Read-ActovynState
    $target = if ($Demo) { 'demo' } else { 'release' }
    $other = if ($Demo) { 'release' } else { 'demo' }
    $services = @($target)
    if (!$state[$other] -or !(Test-ActovynOwner $state[$other] (Get-ActovynListener $state[$other].port))) {
        $services += 'model'
    }
    foreach ($service in $services) {
        $owner = $state[$service]
        if (!$owner) { continue }
        $expectedPort = switch ($service) { release { 8000 } demo { 8013 } model { 11435 } }
        if ($owner.port -ne $expectedPort) { throw "Invalid owned port for $service." }
        $processInfo = Get-ActovynListener $expectedPort
        $expectedCommand = if ($service -ne 'model') {
            $processInfo -and $processInfo.CommandLine.Contains((Join-Path $PSScriptRoot 'serve_actovyn.py'))
        } else {
            $processInfo -and $processInfo.Name -eq 'ollama.exe' -and $processInfo.CommandLine -match '(?i)\bserve\b'
        }
        if ($expectedCommand -and (Test-ActovynOwner $owner $processInfo)) {
            if ($service -ne 'model') {
                if ($owner.stopSignal -notmatch '^stop-[a-f0-9]{32}\.signal$') { throw 'Invalid release stop signal.' }
                [IO.File]::WriteAllText((Join-Path $ActovynRun $owner.stopSignal), '')
                Wait-Process -Id $processInfo.ProcessId -Timeout 25 -ErrorAction Stop
            } else { Stop-Process -Id $processInfo.ProcessId }
            Write-Output "Stopped ACTOVYN-owned $service on port $expectedPort."
        } elseif ($processInfo) {
            Write-Warning "Left the existing listener on port $expectedPort running because its ownership receipt could not be verified."
            continue
        }
        $state.Remove($service)
    }
    Save-ActovynState $state
} finally { $lock.Dispose() }
