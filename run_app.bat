@echo off
setlocal
cd /d "%~dp0"

set "PY_CMD="
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=py -3"
    )
)

if not exist ".venv\Scripts\python.exe" (
    if "%PY_CMD%"=="" (
        echo [ERROR] Python 3.10+ was not found on this PC.
        echo Please install Python from https://www.python.org/downloads/
        echo IMPORTANT: Check "Add Python to PATH" during installation.
        pause
        exit /b 1
    )
    echo [1/3] Creating virtual environment...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import flask, flask_sqlalchemy, pandas, numpy, sklearn, dotenv" >nul 2>nul
if errorlevel 1 (
    echo [2/3] Installing required packages ^(first-time setup, may take 1-2 minutes^)...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Package installation failed. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

set "FLASK_DEBUG=0"
set "OPEN_BROWSER=1"
echo [3/3] Starting StudyPulse AI at http://127.0.0.1:5000 ...
echo Keep this window open while using the app. Press Ctrl+C to stop.
".venv\Scripts\python.exe" app.py
pause
