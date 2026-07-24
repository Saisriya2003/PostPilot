@echo off
echo ========================================
echo STARTING SOCIAL MEDIA BACKEND SERVER
echo ========================================
echo.

cd /d "%~dp0"

set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONWARNINGS=ignore::FutureWarning

set PY=C:\Users\saisr\anaconda3\envs\new\python.exe
set UVICORN=C:\Users\saisr\anaconda3\envs\new\Scripts\uvicorn.exe

if not exist "%PY%" (
    echo ERROR: Python env not found at:
    echo   %PY%
    pause
    exit /b 1
)

echo Using Python:
"%PY%" -c "import sys; print(sys.executable)"
echo.
echo Server:  http://localhost:8000
echo API docs: http://localhost:8000/docs
echo.

"%UVICORN%" app.main:app --reload --host 0.0.0.0 --port 8000
pause
