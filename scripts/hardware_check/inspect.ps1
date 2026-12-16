$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $root 'backend/.venv/Scripts/python.exe'
if (!(Test-Path $python)) { $python = 'python' }
$metrics = (& $python -c 'import json, platform, psutil; m=psutil.virtual_memory(); print(json.dumps(dict(os=platform.platform(), logical=psutil.cpu_count(), physical=psutil.cpu_count(logical=False), total=round(m.total/1024**3,2), available=round(m.available/1024**3,2))))') | ConvertFrom-Json
$cpu = (Get-ItemProperty 'HKLM:/HARDWARE/DESCRIPTION/System/CentralProcessor/0' -Name ProcessorNameString).ProcessorNameString
$gpus = foreach ($adapter in (Get-ChildItem 'HKLM:/SYSTEM/CurrentControlSet/Control/Video' -ErrorAction SilentlyContinue)) {
    $entry = Get-ItemProperty (Join-Path $adapter.PSPath '0000') -ErrorAction SilentlyContinue
    if ($entry.DriverDesc) {
        $vram = if ($entry.'HardwareInformation.qwMemorySize' -gt 0) { "$([math]::Round($entry.'HardwareInformation.qwMemorySize' / 1GB, 2)) GiB reported" } else { 'VRAM unknown' }
        "$($entry.DriverDesc) ($vram)"
    }
}
$drive = Get-PSDrive -Name ([System.IO.Path]::GetPathRoot($root).Substring(0, 1))
$ports = foreach ($port in 5173, 8000) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
    try { $listener.Start(); "$port available on IPv4 loopback" }
    catch { "$port could not be bound on IPv4 loopback" }
    finally { $listener.Stop() }
}
@(
    '# Hardware readiness', '',
    "Snapshot taken on $(Get-Date -Format yyyy-MM-dd). Available RAM and port status are point-in-time readings.", '',
    "- OS $($metrics.os)",
    "- CPU $cpu, $($metrics.physical ?? 'unknown') physical cores, $($metrics.logical) logical cores",
    "- RAM $($metrics.total) GiB usable, $($metrics.available) GiB available",
    "- Graphics $($gpus -join '; ')",
    "- Free project drive space $([math]::Round($drive.Free / 1GB, 2)) GiB",
    "- $(& $python --version), Node $(node --version), npm $(npm --version), $(git --version)",
    "- Ollama CLI discoverable $([bool](Get-Command ollama -ErrorAction SilentlyContinue))",
    "- Project virtual environment present $(Test-Path (Join-Path $root 'backend/.venv'))",
    "- Port check $($ports -join ', ')", '',
    'The initial workspace contained the UI archive and character sheet. No app, Git checkout, or project virtual environment was present. Windows CIM access was denied. This report uses the registry and psutil for hardware metrics.'
) | Set-Content -LiteralPath (Join-Path $root 'docs/feasibility/HARDWARE_REPORT.md') -Encoding utf8
