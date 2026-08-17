@echo off
echo ========================================
echo STARTING SOCIAL MEDIA BACKEND SERVER
echo ========================================
echo.

cd /d "%~dp0"

set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONWARNINGS=ignore::FutureWarning

echo Running server in postpilot conda environment...
conda run --no-capture-output -n postpilot uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
if errorlevel 1 (
    echo.
    echo ERROR: Failed to run backend server. Make sure conda is on your path.
    pause
    exit /b 1
)

