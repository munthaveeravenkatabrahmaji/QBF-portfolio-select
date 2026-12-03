@echo off
setlocal enabledelayedexpansion
title QBF Intelligence Platform - Backend Server

echo ========================================================
echo   QBF Intelligence Platform - Starting Backend Server
echo ========================================================

set "SCRIPT_DIR=%~dp0"

if exist "%SCRIPT_DIR%venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%..\"
    set "PYTHON_EXE=%SCRIPT_DIR%venv\Scripts\python.exe"
) else if exist "%SCRIPT_DIR%backend\venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%"
    set "PYTHON_EXE=%SCRIPT_DIR%backend\venv\Scripts\python.exe"
) else if exist "%SCRIPT_DIR%qbf-platform\backend\venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%qbf-platform\"
    set "PYTHON_EXE=%SCRIPT_DIR%qbf-platform\backend\venv\Scripts\python.exe"
) else if exist "%SCRIPT_DIR%qbf-intelligence-platform\backend\venv\Scripts\python.exe" (
    set "PROJECT_DIR=%SCRIPT_DIR%qbf-intelligence-platform\"
    set "PYTHON_EXE=%SCRIPT_DIR%qbf-intelligence-platform\backend\venv\Scripts\python.exe"
) else (
    echo [ERROR] Could not locate backend virtual environment!
    pause
    exit /b 1
)

cd /d "%PROJECT_DIR%"
set "PYTHONIOENCODING=utf-8"

echo [*] Project directory: %PROJECT_DIR%
echo [*] Starting FastAPI Uvicorn server on http://127.0.0.1:8000 ...
echo [*] Interactive API Docs: http://127.0.0.1:8000/docs
echo [*] Press Ctrl+C to stop.
echo ========================================================
echo.

"%PYTHON_EXE%" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload

pause
