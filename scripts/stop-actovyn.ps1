#Requires -Version 7.4
. (Join-Path $PSScriptRoot 'local-processes.ps1')
$lock = Open-ActovynLock
try {
    $state = Read-ActovynState
    foreach ($service in @('release', 'model')) {
        $owner = $state[$service]
        if (!$owner) { continue }
        $expectedPort = if ($service -eq 'release') { 8000 } else { 11435 }
        if ($owner.port -ne $expectedPort) { throw "Invalid owned port for $service." }
        $processInfo = Get-ActovynListener $expectedPort
        $expectedCommand = if ($service -eq 'release') {
            $processInfo -and $processInfo.CommandLine.Contains((Join-Path $PSScriptRoot 'serve_actovyn.py'))
        } else {
            $processInfo -and $processInfo.Name -eq 'ollama.exe' -and $processInfo.CommandLine -match '(?i)\bserve\b'
        }
        $createdTicks = if ($owner.createdTicks) { [long]$owner.createdTicks } elseif ($owner.created) {
            ([datetimeoffset]$owner.created).UtcTicks
        } else { 0 }
        if ($expectedCommand -and $owner.id -eq $processInfo.ProcessId -and
            $createdTicks -eq $processInfo.CreationDate.ToUniversalTime().Ticks -and
            $owner.command -ceq $processInfo.CommandLine) {
            if ($service -eq 'release') {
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
