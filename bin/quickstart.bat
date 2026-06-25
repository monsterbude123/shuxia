@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
set "ROOT=%~dp0.."
cd /d "%ROOT%"

echo.
echo   +---------------------------------------------------+
echo   ^|  ShuXia QuickStart                                ^|
echo   +---------------------------------------------------+
echo.

:: ---- 1. Environment Check ----
echo   [1/4] Checking environment...
echo.
python --version >nul 2>&1 && echo   [OK] Python OK || (echo   [FAIL] Python MISSING && pause && exit /b 1)
node --version >nul 2>&1 && echo   [OK] Node.js OK || (echo   [FAIL] Node.js MISSING && pause && exit /b 1)
uv --version >nul 2>&1 && echo   [OK] uv OK || (echo   [FAIL] uv MISSING - https://docs.astral.sh/uv && pause && exit /b 1)

:: ---- 2. Install Dependencies ----
echo.
echo   [2/4] Checking dependencies...
if not exist "frontend\node_modules" (
    echo   [*] Installing frontend dependencies...
    cd frontend && call npm install && cd ..
    if !ERRORLEVEL! neq 0 (echo   [FAIL] npm install failed && pause && exit /b 1)
) else (echo   [OK] node_modules found)
if not exist "backend\.venv" (
    echo   [*] Creating backend virtual environment...
    cd backend && call uv sync && cd ..
    if !ERRORLEVEL! neq 0 (echo   [FAIL] uv sync failed && pause && exit /b 1)
) else (echo   [OK] .venv found)

:: ---- 3. Kill old services ----
echo.
echo   [3/4] Stopping old services...
powershell -NoProfile -ExecutionPolicy Bypass -File "bin\ps-ports.ps1" -Action kill 2>nul
timeout /t 1 /nobreak >nul
echo   [OK] Ports cleared

:: ---- 4. Start Services ----
echo.
echo   [4/4] Starting ShuXia services...
set "BE_CMD=cd /d %ROOT%\backend && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8765"
start "ShuXia-BE" /MIN cmd /c "!BE_CMD!"
echo   [OK] Backend  http://127.0.0.1:8765
set "FE_CMD=cd /d %ROOT%\frontend && npx vite --host 127.0.0.1 --port 5173"
start "ShuXia-FE" /MIN cmd /c "!FE_CMD!"
echo   [OK] Frontend http://127.0.0.1:5173
timeout /t 3 /nobreak >nul

echo.
echo   [OK] Opening browser...
start "" http://127.0.0.1:5173
echo.
echo   +---------------------------------------------------+
echo   ^|  ShuXia is running!  Press Enter to stop all      ^|
echo   +---------------------------------------------------+
pause >nul

echo.
echo   Stopping services...
powershell -NoProfile -ExecutionPolicy Bypass -File "bin\ps-ports.ps1" -Action kill 2>nul
echo   All services stopped
timeout /t 2 /nobreak >nul
exit /b 0
