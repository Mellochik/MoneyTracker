@echo off
setlocal
cd /d "%~dp0"

rem MoneyTracker start script.
rem Frontend is built only once (npm install + npm run build).

rem --- Find Python (backend venv, created by `cd backend && uv sync`) ---
set "PY="
if exist "backend\.venv\Scripts\python.exe" set "PY=backend\.venv\Scripts\python.exe"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    where py >nul 2>nul && set "PY=py -3"
)
if not defined PY (
    echo [ERROR] Python not found. Install Python 3.12+ from python.org.
    pause
    exit /b 1
)

rem --- Check dependencies ---
%PY% -c "import uvicorn, fastapi, sqlalchemy, openpyxl" >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python dependencies are missing. Run:
    echo     cd backend ^&^& uv sync
    pause
    exit /b 1
)

rem --- Build frontend if needed ---
if not exist "frontend\dist\index.html" (
    echo [1/2] Building frontend...
    pushd frontend
    call npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed.
        popd
        pause
        exit /b 1
    )
    call npm run build
    popd
)

echo [2/2] Starting server: http://127.0.0.1:8000
echo Stop the server with Ctrl+C.
%PY% -m uvicorn --app-dir backend app.main:app --host 127.0.0.1 --port 8000

pause