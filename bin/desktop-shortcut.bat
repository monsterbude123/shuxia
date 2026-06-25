@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

:: 获取 launch.bat 的绝对路径
set "LAUNCH=%~dp0..\launch.bat"
for %%i in ("%LAUNCH%") do set "LAUNCH_FULL=%%~fi"

:: 桌面路径
set "DESKTOP=%USERPROFILE%\Desktop"
set "SHORTCUT=%DESKTOP%\书侠 ShuXia.lnk"

echo.
echo   ┌─────────────────────────────────────────┐
echo   │  创建书侠桌面快捷方式                      │
echo   └─────────────────────────────────────────┘
echo.
echo   源文件: %LAUNCH_FULL%
echo   快捷方式: %SHORTCUT%
echo.

:: 使用 PowerShell 创建快捷方式
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath = '%LAUNCH_FULL%'; $s.WorkingDirectory = '%~dp0..'; $s.IconLocation = '%~dp0..\frontend\src-tauri\icons\icon.ico'; $s.Description = '书侠 ShuXia - AI 写作引擎'; $s.WindowStyle = 7; $s.Save()"

if %ERRORLEVEL% equ 0 (
    echo   [OK] 桌面快捷方式已创建！
    echo   双击桌面上的"书侠 ShuXia"即可启动
) else (
    echo   [FAIL] 创建失败，请以管理员身份运行
)
echo.
pause
exit /b 0
