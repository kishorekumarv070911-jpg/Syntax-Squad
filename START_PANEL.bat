@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, numpy, scipy, sklearn, rapidfuzz, cryptography, qrcode, PIL, Crypto, dotenv, httpx"
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
echo Starting synthetic GHOST PAPER panel on port 8003...
echo Open http://127.0.0.1:8003/panel after startup completes.
set GHOST_PANEL_COUNTDOWN=180
set GHOST_AUDIT_CHECKPOINT=
set GHOST_AUDIT_PUBLIC_KEY=
set GHOST_AUDIT_KEY_FINGERPRINT=
".venv\Scripts\python.exe" -m uvicorn backend.api.panel_demo:create_app --factory --host 127.0.0.1 --port 8003
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check the error above. Ensure Python is installed and port 8003 is free.
pause
exit /b 1
