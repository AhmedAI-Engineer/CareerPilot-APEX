@echo off
cd /d "%~dp0"
echo ============================================================
echo   CareerPilot v5 Ultimate Edition - Windows One-Click Setup
echo ============================================================

where python >nul 2>nul || where py >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.10+ not found! Install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js / npm not found! Install Node.js LTS from https://nodejs.org/ then restart VS Code.
    pause
    exit /b 1
)

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo [OK] Created .env from .env.example
)

echo.
echo [1/2] Installing Python Backend (.venv)...
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
    py -3.11 -m venv .venv 2>nul || python -m venv .venv
)
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Backend pip install failed. Check your internet connection and retry.
    pause
    exit /b 1
)

echo.
echo [2/2] Installing React Frontend (npm)...
cd /d "%~dp0frontend"
call npm install
if errorlevel 1 (
    echo [ERROR] Frontend npm install failed. Check your internet connection and retry.
    pause
    exit /b 1
)

cd /d "%~dp0"
echo.
echo ============================================================
echo   SETUP COMPLETE! (0 Errors)
echo   Now run: start.bat
echo   Then open: http://localhost:5173
echo ============================================================
pause
