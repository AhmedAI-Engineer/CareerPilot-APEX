@echo off
cd /d "%~dp0"
echo ============================================================
echo   Launching CareerPilot APEX v6.0 (Backend 8000 + React UI 5173)
echo   Tip: Close any older CareerPilot terminals first!
echo ============================================================
if not exist "%~dp0backend\.venv\Scripts\python.exe" (
    echo [INFO] Virtual environment not found. Running setup.bat first...
    call "%~dp0setup.bat"
)
start "CareerPilot v4 Backend (Port 8000)" cmd /k "cd /d "%~dp0backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
timeout /t 3 /nobreak >nul
start "CareerPilot v4 Frontend (Port 5173)" cmd /k "cd /d "%~dp0frontend" && npm run dev -- --port 5173"
echo.
echo Backend  : http://127.0.0.1:8000/docs
echo Frontend : http://localhost:5173
echo Both servers started in separate windows.
