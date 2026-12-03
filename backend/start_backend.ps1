# QBF Intelligence Platform - Backend Server Launcher
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if (Test-Path "$ScriptDir\venv\Scripts\python.exe") {
    $ProjectDir = (Resolve-Path "$ScriptDir\..").Path
    $VenvPython = "$ScriptDir\venv\Scripts\python.exe"
} elseif (Test-Path "$ScriptDir\backend\venv\Scripts\python.exe") {
    $ProjectDir = $ScriptDir
    $VenvPython = "$ScriptDir\backend\venv\Scripts\python.exe"
} elseif (Test-Path "$ScriptDir\qbf-platform\backend\venv\Scripts\python.exe") {
    $ProjectDir = "$ScriptDir\qbf-platform"
    $VenvPython = "$ScriptDir\qbf-platform\backend\venv\Scripts\python.exe"
} elseif (Test-Path "$ScriptDir\qbf-intelligence-platform\backend\venv\Scripts\python.exe") {
    $ProjectDir = "$ScriptDir\qbf-intelligence-platform"
    $VenvPython = "$ScriptDir\qbf-intelligence-platform\backend\venv\Scripts\python.exe"
} else {
    Write-Error "Could not locate backend virtual environment at backend\venv\"
    exit 1
}

Set-Location $ProjectDir
$env:PYTHONIOENCODING = "utf-8"

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  QBF Intelligence Platform - Starting Backend Server" -ForegroundColor Green
Write-Host "  API URL:  http://127.0.0.1:8000" -ForegroundColor Yellow
Write-Host "  API Docs: http://127.0.0.1:8000/docs" -ForegroundColor Yellow
Write-Host "  Health:   http://127.0.0.1:8000/api/health" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

& $VenvPython -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
