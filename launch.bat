@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
set "ROOT=%~dp0"

title 书侠 ShuXia - 启动中...

echo.
echo   ┌─────────────────────────────────────────┐
echo   │  书侠 ShuXia  v0.3                       │
echo   │  API :8765  │  Web :5173                 │
echo   └─────────────────────────────────────────┘
echo.

:: ── 杀掉旧进程 ──
echo   [*] 清理旧端口...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetTCPConnection -LocalPort 8765,5173 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $$_.OwningProcess -Force -ErrorAction SilentlyContinue }" 2>nul
timeout /t 1 /nobreak >nul

:: ── 检查依赖 ──
if not exist "%ROOT%frontend\node_modules" (
    echo   [!] 首次运行，安装前端依赖...
    cd /d "%ROOT%frontend" && call npm install && cd /d "%ROOT%"
)
if not exist "%ROOT%backend\.venv" (
    echo   [!] 首次运行，创建 Python 虚拟环境...
    cd /d "%ROOT%backend" && uv sync && cd /d "%ROOT%"
)

:: ── 启动后端 ──
echo   [+] 启动后端...
set "BE_CMD=cd /d %ROOT%backend && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8765 --log-level warning"
start "ShuXia-API" /MIN cmd /c "!BE_CMD!"

:: ── 启动前端 ──
echo   [+] 启动前端...
set "FE_CMD=cd /d %ROOT%frontend && npx vite --host 127.0.0.1 --port 5173 --strictPort"
start "ShuXia-Web" /MIN cmd /c "!FE_CMD!"

:: ── 等待服务就绪 ──
echo   [*] 等待服务就绪...
timeout /t 4 /nobreak >nul

:: ── 打开浏览器 ──
echo   [+] 打开浏览器...
start "" http://127.0.0.1:5173

echo.
echo   ┌─────────────────────────────────────────┐
echo   │  书侠已启动！                             │
echo   │  关闭此窗口将同时停止所有服务              │
echo   └─────────────────────────────────────────┘
echo.
echo   按任意键停止所有服务...
pause >nul

echo   [*] 停止服务中...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetTCPConnection -LocalPort 8765,5173 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $$_.OwningProcess -Force -ErrorAction SilentlyContinue }" 2>nul
echo   已停止
timeout /t 2 /nobreak >nul
exit /b 0
