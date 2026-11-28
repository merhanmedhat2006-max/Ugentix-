@echo off
REM UGENTIX portable - double-click to run. No Docker, no install.
setlocal
cd /d "%~dp0"

if not exist .env (
  echo GEMINI_API_KEY=> .env
  echo SECRET_KEY=change-this-to-a-long-random-string>> .env
  echo First run: opening .env - paste your Gemini key from https://aistudio.google.com/apikey after the = sign.
  echo ^(Without a key the agents run rule-based instead of AI.^) Save and close Notepad, then press a key.
  notepad .env
  pause
)

set UGENTIX_ENV_FILE=%~dp0.env
set FRONTEND_DIST=%~dp0frontend
set PLAYWRIGHT_BROWSERS_PATH=%~dp0ms-playwright
set DATABASE_URL=sqlite:///%~dp0ugentix-data.db
set PORT=8000

echo Starting UGENTIX on http://localhost:8000 - keep this window open while you use it.
start "" http://localhost:8000
"%~dp0ugentix-server.exe"
