# QBF Intelligence Platform - Frontend UI Launcher
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if (Test-Path "$ScriptDir\frontend") {
    $FrontendDir = "$ScriptDir\frontend"
} elseif (Test-Path "$ScriptDir\qbf-intelligence-platform\frontend") {
    $FrontendDir = "$ScriptDir\qbf-intelligence-platform\frontend"
} else {
    Write-Error "Could not locate frontend directory."
    exit 1
}

Set-Location $FrontendDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  QBF Intelligence Platform - Starting Frontend" -ForegroundColor Green
Write-Host "  URL: http://localhost:5173" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Cyan

npm run dev
