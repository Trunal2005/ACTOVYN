#Requires -Version 7.4
. (Join-Path $PSScriptRoot 'local-processes.ps1')
$python = Join-Path $ActovynRoot 'backend/.venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
    $systemPython = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($systemPython) { & $systemPython.Source --version }
    throw 'The ACTOVYN Python environment is missing. Double-click SETUP_ACTOVYN.cmd.'
}
$runtime = Get-ActovynEnvironment
foreach ($key in $runtime.Keys) { [Environment]::SetEnvironmentVariable($key,$runtime[$key],'Process') }
Invoke-ActovynNative $python (Join-Path $PSScriptRoot 'check_actovyn.py')
