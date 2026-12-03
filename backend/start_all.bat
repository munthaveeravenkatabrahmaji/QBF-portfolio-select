@echo off
setlocal enabledelayedexpansion
title QBF Intelligence Platform - Full Stack Launcher

echo ========================================================
echo   QBF Intelligence Platform - Full Stack Launcher
echo ========================================================

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%..\"
) else if exist "%SCRIPT_DIR%backend\venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%"
) else if exist "%SCRIPT_DIR%qbf-platform\backend\venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%qbf-platform\"
) else if exist "%SCRIPT_DIR%qbf-intelligence-platform\backend\venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%qbf-intelligence-platform\"
) else (
    echo [ERROR] Could not locate project directory!
    pause
    exit /b 1
)

echo [*] Launching Backend Server in new window...
start "QBF Backend Server (Port 8000)" cmd /k "cd /d %PROJECT_DIR% && call start_backend.bat"

echo [*] Launching Frontend Server in new window...
start "QBF Frontend UI (Port 5173)" cmd /k "cd /d %PROJECT_DIR% && call start_frontend.bat"

echo.
echo ========================================================
echo   Both services started!
echo   Frontend: http://localhost:5173
echo   Backend:  http://127.0.0.1:8000/docs
echo ========================================================
