#Requires -Version 7.4
param([switch]$ProvisionDemoMedia)
. (Join-Path $PSScriptRoot 'local-processes.ps1')
$lock = Open-ActovynLock
try {
    $npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
    $node = Get-Command node.exe -ErrorAction SilentlyContinue
    if (!$npm -or !$node) { throw 'Install Node.js and npm from https://nodejs.org/en/download, then rerun setup.' }
    $nodeVersion = [version]((& $node.Source --version).TrimStart('v'))
    if ($nodeVersion -lt [version]'20.19' -or ($nodeVersion.Major -ge 21 -and $nodeVersion -lt [version]'22.12')) {
        throw 'Install a supported Node.js release (20.19+ on Node 20 or 22.12+) from https://nodejs.org/en/download.'
    }

    $venv = Join-Path $ActovynRoot 'backend/.venv'
    $python = Join-Path $venv 'Scripts/python.exe'
    if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
        $py = Get-Command py.exe -ErrorAction SilentlyContinue
        $base = Get-Command python.exe -ErrorAction SilentlyContinue
        if ($py -and (& $py.Source -3.13 -c 'import sys; print(sys.executable)' 2>$null) -and !$LASTEXITCODE) {
            Invoke-ActovynNative $py.Source -3.13 -m venv $venv
        } elseif ($base -and (& $base.Source -c 'import struct,sys; print(int(sys.version_info[:2] == (3,13) and struct.calcsize("P") == 8))' 2>$null) -eq '1') {
            Invoke-ActovynNative $base.Source -m venv $venv
        } else { throw 'Install Python 3.13 x64 from https://www.python.org/downloads/windows/ and rerun setup.' }
    }
    Invoke-ActovynNative $python -c 'import struct,sys; sys.exit(0 if sys.version_info[:2] == (3,13) and struct.calcsize("P") == 8 else "ACTOVYN requires Python 3.13 x64. Recreate the local virtual environment with that version.")'
    $requirements = Join-Path $ActovynRoot 'backend/requirements.lock'
    & $python (Join-Path $PSScriptRoot 'check_actovyn.py') --packages-only --quiet
    if ($LASTEXITCODE) {
        Invoke-ActovynNative $python -m pip install --disable-pip-version-check -r $requirements
    } else { Write-Output 'Backend dependencies already match the lock.' }
    Invoke-ActovynNative $python -m pip check
    Invoke-ActovynNative $python (Join-Path $PSScriptRoot 'check_actovyn.py') --packages-only
    $frontend = Join-Path $ActovynRoot 'frontend'
    $npmLock = Join-Path $frontend 'package-lock.json'
    $stamp = Join-Path $ActovynRun 'npm-install.sha256'
    $fingerprint = "$( (Get-FileHash -LiteralPath $npmLock).Hash ):${nodeVersion}:$( & $npm.Source --version )"
    if (!(Test-Path -LiteralPath (Join-Path $frontend 'node_modules/.bin/vite.cmd')) -or
        !(Test-Path -LiteralPath $stamp) -or (Get-Content -LiteralPath $stamp -Raw).Trim() -ne $fingerprint) {
        Invoke-ActovynNative $npm.Source --prefix $frontend ci --no-audit --no-fund
        Set-Content -LiteralPath $stamp -Value $fingerprint -Encoding ascii
    } else { Write-Output 'Frontend dependencies already match this setup.' }
    try { Invoke-ActovynNative $npm.Source --prefix $frontend run build }
    catch { throw 'Frontend build failed. Review the output above. To repair local packages, run npm ci in frontend and rerun SETUP_ACTOVYN.cmd.' }

    $providerEnv = Get-ActovynEnvironment
    foreach ($key in $providerEnv.Keys) { [Environment]::SetEnvironmentVariable($key,$providerEnv[$key],'Process') }
    if ($ProvisionDemoMedia) {
        $meta = Get-Content (Join-Path $frontend 'public/assets/demo/manifest.json') -Raw | ConvertFrom-Json
        $media = if ($env:ACTOVYN_DEMO_MEDIA_DIR) { $env:ACTOVYN_DEMO_MEDIA_DIR } else { Join-Path $ActovynRoot 'data/demo-media' }
        foreach ($item in @($meta.full,$meta.short)) {
            $installed = Test-Path -LiteralPath (Join-Path $media $item.file) -PathType Leaf
            Write-Output "$($item.file) | offline product demonstration | $($item.bytes) bytes | optional | local file present: $installed"
        }
        Write-Output 'ACTOVYN project media. See LICENSING.md for reuse terms.'
        if ((Read-Host 'Download and verify the optional videos from GitHub? [y/N]') -ceq 'y') {
            Invoke-ActovynNative $python (Join-Path $PSScriptRoot 'demo_video/provision.py') --media-dir $media
        }
    }
    Invoke-ActovynNative $python (Join-Path $PSScriptRoot 'check_actovyn.py')
    Write-Output 'Setup finished. Double-click START_ACTOVYN.cmd.'
} finally { $lock.Dispose() }
