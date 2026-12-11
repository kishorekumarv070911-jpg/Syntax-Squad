@echo off
setlocal
cd /d "%~dp0"
title GHOST PAPER - Hackathon Panel
echo GHOST PAPER - synthetic demonstration only
echo.
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>&1
if errorlevel 1 goto python
py -3 -m venv .venv
if errorlevel 1 goto failed
goto install
:python
python -m venv .venv
if errorlevel 1 goto failed
:install
echo Checking dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
set "GHOST_PANEL_COUNTDOWN=180"
set "GHOST_AUDIT_CHECKPOINT="
set "GHOST_AUDIT_PUBLIC_KEY="
set "GHOST_AUDIT_KEY_FINGERPRINT="
echo.
echo Open http://127.0.0.1:8003/panel after startup completes.
echo Temporary credentials appear in this window. Do not share them.
echo Press Ctrl+C to stop the server.
".venv\Scripts\python.exe" -m uvicorn backend.api.panel_demo:create_app --factory --host 127.0.0.1 --port 8003
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or startup failed. Read the error above. Check Python, dependencies and port 8003.
pause
exit /b 1
