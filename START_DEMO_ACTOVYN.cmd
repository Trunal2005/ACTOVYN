@echo off
setlocal
where pwsh.exe >nul 2>&1
if errorlevel 1 (
    echo PowerShell 7.4 or newer is required.
    echo https://learn.microsoft.com/powershell/scripting/install/installing-powershell-on-windows
    if not defined ACTOVYN_NO_PAUSE pause
    exit /b 1
)
pwsh.exe -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0scripts\start-actovyn.ps1" -Demo -OpenWorkspace
set "actovyn_result=%errorlevel%"
if not defined ACTOVYN_NO_PAUSE if not "%actovyn_result%"=="0" pause
exit /b %actovyn_result%
