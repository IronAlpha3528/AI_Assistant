# start_frontend.ps1
# Starts the React Vite frontend dev server

Write-Host "Starting AI Assistant Frontend..." -ForegroundColor Cyan

$FrontendDir = Join-Path $PSScriptRoot "frontend"

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "Installing npm dependencies..." -ForegroundColor Yellow
    Set-Location $FrontendDir
    cmd /c "npm install"
}

Write-Host "Frontend will be available at: http://localhost:5173" -ForegroundColor Green
Write-Host ""

Set-Location $FrontendDir
cmd /c "npm run dev"
