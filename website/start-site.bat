@echo off
setlocal
cd /d "%~dp0"
title Eskisehir Road - keep this window open
set "PYTHONUTF8=1"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "node_modules\vite\bin\vite.js" goto setup
".venv\Scripts\python.exe" tools\check_inputs.py
if errorlevel 1 echo Starting with the available data. See outputs\README.md for the full archive.
".venv\Scripts\python.exe" tools\run_site.py %*
if errorlevel 1 goto failed
exit /b 0

:setup
echo Run setup.bat first. It installs the website and dashboard packages.
:failed
if /i not "%~1"=="--no-browser" pause
exit /b 1
