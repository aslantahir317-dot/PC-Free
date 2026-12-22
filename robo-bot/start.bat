@echo off
setlocal
cd /d "%~dp0"
echo ROBO BOT - PC-Free Windows desktop
set /p ROBO_BOT_API_KEY=Enter a private API key (do not share it): 
if "%ROBO_BOT_API_KEY%"=="" (
  echo API key is required.
  pause
  exit /b 1
)
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3 is required. Install Python 3.11 or newer, then run this file again.
  pause
  exit /b 1
)
py -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)
echo Starting ROBO BOT on localhost:8765
py -m uvicorn app:app --host 127.0.0.1 --port 8765
pause
