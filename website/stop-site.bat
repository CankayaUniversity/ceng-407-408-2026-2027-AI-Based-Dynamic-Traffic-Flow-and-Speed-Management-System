@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo No launcher was found for this project.
    exit /b 0
)
".venv\Scripts\python.exe" tools\run_site.py --stop
