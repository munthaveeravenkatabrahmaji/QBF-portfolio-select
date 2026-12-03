@echo off
setlocal enabledelayedexpansion
title QBF Intelligence Platform - Frontend UI

echo ========================================================
echo   QBF Intelligence Platform - Starting Frontend
echo ========================================================

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%..\frontend\node_modules" (
    set "FRONTEND_DIR=%SCRIPT_DIR%..\frontend"
) else if exist "%SCRIPT_DIR%frontend\node_modules" (
    set "FRONTEND_DIR=%SCRIPT_DIR%frontend"
) else if exist "%SCRIPT_DIR%qbf-platform\frontend\node_modules" (
    set "FRONTEND_DIR=%SCRIPT_DIR%qbf-platform\frontend"
) else if exist "%SCRIPT_DIR%qbf-intelligence-platform\frontend\node_modules" (
    set "FRONTEND_DIR=%SCRIPT_DIR%qbf-intelligence-platform\frontend"
) else (
    echo [ERROR] Could not locate frontend directory!
    pause
    exit /b 1
)

cd /d "%FRONTEND_DIR%"
echo [*] Frontend directory: %FRONTEND_DIR%
echo [*] Starting Vite dev server on http://localhost:5173 ...
echo ========================================================
echo.

call npm run dev

pause
