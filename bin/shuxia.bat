@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

set "ROOT=%~dp0.."
set "BACKEND=%ROOT%\backend"
set "FRONTEND=%ROOT%\frontend"
set "TITLE=ShuXia v0.3"

if /i "%~1"==""           goto :start
if /i "%~1"=="start"       goto :start
if /i "%~1"=="dev"         goto :dev
if /i "%~1"=="stop"        goto :stop
if /i "%~1"=="build"       goto :build
if /i "%~1"=="status"      goto :status
if /i "%~1"=="install"     goto :install
if /i "%~1"=="doctor"      goto :doctor
if /i "%~1"=="help"        goto :help
if /i "%~1"=="-h"          goto :help
if /i "%~1"=="--help"      goto :help
echo [ERROR] Unknown command: %~1
echo [TIP] Try shuxia.bat help
exit /b 1

:banner
echo.
echo   +---------------------------------------------------+
echo   ^|  %% ShuXia - AI Writing Engine                  ^|
echo   ^|  API :8765  ^|  Web :5173  ^|  SQLite + ChromaDB  ^|
echo   +---------------------------------------------------+
echo.
exit /b

:help
call :banner
echo Usage: shuxia.bat [start^|dev^|stop^|build^|status^|install^|doctor^|help]
echo.
echo   start     Start backend + frontend (production mode)
echo   dev       Start backend + frontend (dev mode with reload)
echo   stop      Stop all ShuXia services
echo   build     Build Tauri desktop app
echo   status    Check service status
echo   install   Install dependencies (npm + uv)
echo   doctor    Check environment (Python/Node/uv + ports)
echo   help      Show this help
echo.
echo Default: shuxia.bat = shuxia.bat start
echo.
exit /b 0

:doctor
call :banner
echo   --- Environment Check ---
echo.
echo [Python]
python --version 2>nul || echo   MISSING Python
echo [Node  ]
node --version 2>nul || echo   MISSING Node.js
echo [npm   ]
npm --version 2>nul || echo   MISSING npm
echo [uv    ]
uv --version 2>nul || echo   MISSING uv
echo.
echo [Ports]
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ps-ports.ps1" -Action check
echo.
echo [Dependencies]
if exist "%FRONTEND%\node_modules" (echo   node_modules found) else (echo   node_modules MISSING (run install))
if exist "%BACKEND%\.venv" (echo   .venv found) else (echo   .venv MISSING (run install))
echo.
exit /b 0

:status
title %TITLE% - Status
call :banner
echo   --- Service Status ---
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ps-ports.ps1" -Action status
echo.
exit /b 0

:stop
title %TITLE% - Stopping
call :banner
echo   Stopping services...
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ps-ports.ps1" -Action kill
echo.
echo   All services stopped
timeout /t 2 /nobreak >nul
exit /b 0

:install
title %TITLE% - Install
call :banner
echo   --- Install Dependencies ---
echo.
echo   [1/2] Running npm install...
cd /d "%FRONTEND%"
call npm install 2>&1
if !ERRORLEVEL! neq 0 goto :_inst_npm_fail

echo   [OK] Frontend dependencies installed
echo.
echo   [2/2] Running uv sync...
cd /d "%BACKEND%"
if exist ".venv" goto :_inst_skip_be
uv sync 2>&1
if !ERRORLEVEL! neq 0 goto :_inst_uv_fail
echo   [OK] Backend dependencies installed
cd /d "%ROOT%"
goto :_inst_done

:_inst_skip_be
echo   [SKIP] .venv already exists
cd /d "%ROOT%"
goto :_inst_done

:_inst_npm_fail
echo   [FAIL] npm install failed - check Node.js
cd /d "%ROOT%"
pause
exit /b 1

:_inst_uv_fail
echo   [FAIL] uv sync failed - check Python/uv
cd /d "%ROOT%"
pause
exit /b 1

:_inst_done
echo.
echo   Install complete!
timeout /t 3 /nobreak >nul
exit /b 0

:build
title %TITLE% - Build
call :banner
echo   Tauri build command (run in frontend/):
echo     cd frontend ^&^& npm run tauri build
echo.
exit /b 1

:dev
title %TITLE% - Dev Mode
call :banner
call :_kill_ports
call :_ensure_deps
call :_start_backend
call :_start_frontend
echo   Waiting for services...
timeout /t 3 /nobreak >nul
echo.
echo   ================================================
echo     API: http://127.0.0.1:8765
echo     Web: http://127.0.0.1:5173
echo     Press Enter to stop all services...
echo   ================================================
pause >nul
goto :stop

:start
title %TITLE% - Running
call :banner
call :_kill_ports
call :_ensure_deps
call :_start_backend
call :_start_frontend
echo   Waiting for services...
timeout /t 3 /nobreak >nul
echo.
echo   ================================================
echo     ShuXia is running!
echo   ================================================
echo.
start "" http://127.0.0.1:5173
echo   Press Enter to stop all services...
pause >nul
goto :stop

::
:: Internal helpers
::

:_kill_ports
echo   [*] Clearing ports...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ps-ports.ps1" -Action kill
timeout /t 1 /nobreak >nul
exit /b

:_ensure_deps
if exist "%FRONTEND%\node_modules" goto :_deps_check_be
echo   [*] Installing node_modules (one-time)...
cd /d "%FRONTEND%" && call npm install && cd /d "%ROOT%"
if !ERRORLEVEL! neq 0 goto :_deps_fe_fail

:_deps_check_be
if exist "%BACKEND%\.venv" goto :_deps_done
echo   [*] Creating .venv (one-time)...
cd /d "%BACKEND%" && uv sync && cd /d "%ROOT%"
if !ERRORLEVEL! neq 0 goto :_deps_be_fail

:_deps_done
exit /b

:_deps_fe_fail
echo   [FAIL] npm install failed
pause
exit /b 1

:_deps_be_fail
echo   [FAIL] uv sync failed
pause
exit /b 1

:_start_backend
echo   [+] Starting backend on :8765
set "BE_CMD=cd /d %BACKEND% && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8765"
start "ShuXia-BE" /MIN cmd /c "!BE_CMD!"
exit /b

:_start_frontend
echo   [+] Starting frontend on :5173
set "FE_CMD=cd /d %FRONTEND% && npx vite --host 127.0.0.1 --port 5173"
start "ShuXia-FE" /MIN cmd /c "!FE_CMD!"
exit /b
