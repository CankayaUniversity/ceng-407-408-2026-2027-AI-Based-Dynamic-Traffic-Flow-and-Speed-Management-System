@echo off
rem Eskisehir Road traffic project: starts the dashboard (Streamlit) and the website (Vite), then opens the site.
rem Double-click to run. Close everything with stop-site.bat (or close the two windows). No internet needed.
title Eskisehir Road - start
cd /d "%~dp0"

set SITE=http://localhost:5173

rem Already running: just open the browser
curl -s -o nul %SITE% && (
    echo The site is already running, opening the browser...
    start "" %SITE%
    exit /b
)

where py >nul 2>nul || (echo ERROR: Python ^(py^) was not found. & pause & exit /b 1)
where npm.cmd >nul 2>nul || (echo ERROR: Node.js ^(npm^) was not found. & pause & exit /b 1)

echo Starting the simulation dashboard...
start "Simulation dashboard (Streamlit) - keep open" cmd /k py -m streamlit run traffic_dashboard/app.py

echo Starting the website...
start "Website (Vite) - keep open" cmd /k npm.cmd run dev -- --port 5173 --strictPort

echo Waiting for the site to be ready...
set /a tries=0
:wait
timeout /t 1 /nobreak >nul
curl -s -o nul %SITE% && goto ready
set /a tries+=1
if %tries% lss 60 goto wait
echo The site did not start within 60 seconds. Check the error in the "Website" window.
pause
exit /b 1

:ready
rem short pause so the dashboard is up as well
timeout /t 3 /nobreak >nul
start "" %SITE%
echo Site is open: %SITE%   (Simulation is in the top menu)
timeout /t 5 >nul
