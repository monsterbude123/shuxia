@echo off
chcp 65001 >nul
set "ROOT=%~dp0.."
title 书侠 ShuXia - Docker

echo.
echo   ^| 书侠 ShuXia — Docker 模式
echo   ^| 依赖在镜像内，只有 data 卷持久化
echo.

cd /d "%ROOT%"

:menu
echo   [1] 启动服务
echo   [2] 停止服务
echo   [3] 重建并启动（依赖变更时）
echo   [4] 查看日志
echo   [5] 完全重置（清数据）
echo   [0] 退出
echo.
set /p choice="  选择: "

if "%choice%"=="1" goto start
if "%choice%"=="2" goto stop
if "%choice%"=="3" goto rebuild
if "%choice%"=="4" goto logs
if "%choice%"=="5" goto reset
if "%choice%"=="0" exit /b 0
goto menu

:start
echo   [+] 启动服务...
docker compose up -d
echo   [OK] http://localhost:5173
timeout /t 3 /nobreak >nul
goto menu

:stop
echo   [-] 停止服务...
docker compose down
echo   [OK]
timeout /t 2 /nobreak >nul
goto menu

:rebuild
echo   [*] 重建镜像并启动...
docker compose up -d --build
echo   [OK]
timeout /t 3 /nobreak >nul
goto menu

:logs
docker compose logs -f --tail=50
goto menu

:reset
echo   [!!] 将删除所有数据！确认？(y/n)
set /p confirm=
if /i not "%confirm%"=="y" goto menu
docker compose down -v
docker compose up -d --build
echo   [OK] 已重建
timeout /t 3 /nobreak >nul
goto menu
