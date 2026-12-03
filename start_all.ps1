# QBF Intelligence Platform - Full Stack Launcher
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if (Test-Path "$ScriptDir\backend\venv\Scripts\python.exe") {
    $ProjectDir = $ScriptDir
} elseif (Test-Path "$ScriptDir\qbf-intelligence-platform\backend\venv\Scripts\python.exe") {
    $ProjectDir = "$ScriptDir\qbf-intelligence-platform"
} else {
    Write-Error "Could not locate project directory."
    exit 1
}

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  QBF Intelligence Platform - Full Stack Launcher" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Cyan

Write-Host "[*] Launching Backend Server on http://127.0.0.1:8000 ..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "$ProjectDir\start_backend.ps1"

Write-Host "[*] Launching Frontend Server on http://localhost:5173 ..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "$ProjectDir\start_frontend.ps1"

Write-Host "`nBoth services launched in separate windows!" -ForegroundColor Green
Write-Host "  Frontend: http://localhost:5173" -ForegroundColor Cyan
Write-Host "  Backend:  http://127.0.0.1:8000/docs" -ForegroundColor Cyan
