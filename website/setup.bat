@echo off
setlocal
cd /d "%~dp0"
title Eskisehir Road - setup
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PY=py"
where py.exe >nul 2>nul || set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>nul
if errorlevel 1 (
    echo Install Python 3.11 or newer with the Python launcher, then reopen setup.bat.
    goto fail
)
node -e "const [m,n]=process.versions.node.split('.').map(Number); process.exit((m===20 && n>=19) || m>22 || (m===22 && n>=12) ? 0 : 1)" 2>nul
if errorlevel 1 (
    echo Install a current Node.js LTS version ^(22.12+ or 24 LTS recommended^) and reopen setup.bat.
    goto fail
)
where npm.cmd >nul 2>nul || goto fail

echo [1/3] Preparing the dashboard...
if not exist ".venv\Scripts\python.exe" (
    %PY% -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r traffic_dashboard\requirements.txt
if errorlevel 1 goto fail

echo [2/3] Installing the website packages...
if exist "node_modules" (
    call npm.cmd install --no-save --no-audit --no-fund --prefer-offline
) else (
    call npm.cmd ci --no-audit --no-fund --prefer-offline
)
if errorlevel 1 goto fail

echo [3/3] Checking the recorded runs...
".venv\Scripts\python.exe" tools\check_inputs.py
if errorlevel 1 goto data
echo Setup complete. Open start-site.bat to launch the website and dashboard.
if /i not "%~1"=="--no-pause" pause
exit /b 0

:data
echo The software is installed. See outputs\README.md for the four-week download.
echo After extracting the data you can open start-site.bat directly.
if /i not "%~1"=="--no-pause" pause
exit /b 2

:fail
echo Setup failed. Check the first error above and try again.
if /i not "%~1"=="--no-pause" pause
exit /b 1
