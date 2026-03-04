@echo off
setlocal

REM Legal Intake & Triage System — One-command startup (Windows)
REM Usage: start.bat

set API_PORT=8000
set FRONTEND_PORT=8501

REM Check Python
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo ERROR: Python 3 is required but not installed.
    echo Install it from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Set up virtual environment
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM Install dependencies
python -c "import fastapi" >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo Installing dependencies (first run)...
    pip install -e ".[dev]" --quiet
)

REM Start API server
echo Starting API server on port %API_PORT%...
start /b uvicorn legal_intake.main:app --host 0.0.0.0 --port %API_PORT%

REM Wait for API
echo Waiting for API server...
timeout /t 5 /nobreak >nul

REM Start Streamlit
echo Starting frontend on port %FRONTEND_PORT%...
start /b streamlit run lit_frontend/app.py --server.port %FRONTEND_PORT% --server.headless true --browser.gatherUsageStats false

timeout /t 3 /nobreak >nul

echo.
echo ============================================
echo   Legal Intake ^& Triage System is running!
echo   Frontend: http://localhost:%FRONTEND_PORT%
echo   API docs: http://localhost:%API_PORT%/docs
echo   Press Ctrl+C to stop
echo ============================================
echo.

start http://localhost:%FRONTEND_PORT%

REM Keep window open
pause
