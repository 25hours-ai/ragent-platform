@echo off
:: Unified launcher for RAGent-Platform

echo.
echo RAGent-Platform Launcher
echo =========================
echo 1. Start Chroma Vector DB
echo 2. Start API Server
echo 3. Exit
echo.

set /p choice="Select an option (1-3): "

if "%choice%"=="1" goto start_chroma
if "%choice%"=="2" goto start_api
if "%choice%"=="3" exit /b 0

echo Invalid choice. Please enter 1, 2, or 3.
pause
exit /b 1

:start_chroma
call scripts\start_chroma.bat
exit /b 0

:start_api
call scripts\start_api.bat
exit /b 0