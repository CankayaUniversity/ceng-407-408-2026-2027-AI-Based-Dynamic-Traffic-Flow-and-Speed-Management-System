@echo off
rem Stops the website (port 5173) and the simulation dashboard (port 8503) started by start-site.bat.
rem Closes the program listening on each port together with the "keep open" window that runs it.
title Eskisehir Road - stop
echo Stopping the servers...
powershell -NoProfile -Command "$c = Get-NetTCPConnection -State Listen -LocalPort 5173,8503 -ErrorAction SilentlyContinue; if (-not $c) { 'No server is running.'; exit }; foreach ($id in ($c.OwningProcess | Sort-Object -Unique)) { $p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $id); $top = $p; while ($p) { if ($p.Name -eq 'cmd.exe' -and $p.CommandLine -match '/k') { $top = $p; break }; $p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $p.ParentProcessId) }; taskkill /T /F /PID $top.ProcessId | Out-Null; 'Stopped: ' + $top.Name + ' (' + $top.ProcessId + ')' }"
echo.
echo Done. The website and the simulation dashboard are closed.
timeout /t 4 >nul
