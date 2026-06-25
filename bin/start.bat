@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
set "ROOT=%~dp0.."
title 书侠 ShuXia

echo.
echo   ^| 书侠 ShuXia 启动中...

:: 清理旧端口
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ps-ports.ps1" -Action kill 2>nul

:: 检查依赖
if not exist "%ROOT%frontend\node_modules" (
    echo   [*] 安装前端依赖...
    cd /d "%ROOT%frontend" && call npm install && cd /d "%ROOT%"
)
if not exist "%ROOT%backend\.venv" (
    echo   [*] 创建 Python 环境...
    cd /d "%ROOT%backend" && uv sync && cd /d "%ROOT%"
)

:: 启动后端
echo   [+] 后端 :8765
start "ShuXia-API" cmd /c "cd /d %ROOT%backend && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8765 --log-level warning"

:: 启动前端
echo   [+] 前端 :5173
start "ShuXia-Web" cmd /c "cd /d %ROOT%frontend && npx vite --host 127.0.0.1 --port 5173 --strictPort"

:: 等待 + 打开浏览器
echo   [*] 等待服务就绪...
timeout /t 5 /nobreak >nul
start "" http://127.0.0.1:5173

echo.
echo   ^| 书侠已启动！关闭此窗口停止所有服务
echo.
pause >nul

:: 停止
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ps-ports.ps1" -Action kill 2>nul
echo   已停止
exit /b 0
