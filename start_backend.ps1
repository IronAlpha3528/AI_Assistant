# start_backend.ps1
# Starts the FastAPI backend server using the existing venv

Write-Host "Starting AI Assistant Backend..." -ForegroundColor Cyan

$PythonExe = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
$UvicornExe = Join-Path $PSScriptRoot "venv\Scripts\uvicorn.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "ERROR: venv not found. Please create it first:" -ForegroundColor Red
    Write-Host "  python -m venv venv" -ForegroundColor Yellow
    Write-Host "  venv\Scripts\pip.exe install -r backend\requirements.txt" -ForegroundColor Yellow
    exit 1
}

Write-Host "Using Python: $PythonExe" -ForegroundColor Green
Write-Host "Backend will be available at: http://localhost:8000" -ForegroundColor Green
Write-Host "API Docs: http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""

& $UvicornExe app.main:app --reload --host 0.0.0.0 --port 8000 --app-dir backend --reload-dir backend
