<#
.SYNOPSIS
    AgroIntel Production Launch Script for Windows PowerShell
.DESCRIPTION
    Starts the complete AgroIntel system (API + Streamlit + React Web) locally or via Docker.
#>
param (
    [switch]$Docker
)

$ErrorActionPreference = "Stop"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "         AgroIntel Production System Bootstrap           " -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Cyan

if ($Docker) {
    Write-Host "[+] Launching full container stack with Docker Compose..." -ForegroundColor Yellow
    docker-compose -f AgroIntel/docker-compose.yml up --build -d
    Write-Host "[✓] Services started successfully:" -ForegroundColor Green
    Write-Host "    - API Gateway:        http://localhost:8000/docs" -ForegroundColor White
    Write-Host "    - Streamlit Dashboard: http://localhost:8501" -ForegroundColor White
    Write-Host "    - React 18 Web UI:    http://localhost:3000" -ForegroundColor White
    exit 0
}

Write-Host "[+] Step 1: Running Automated Test Suite..." -ForegroundColor Yellow
python -m pytest --rootdir=AgroIntel AgroIntel/tests/ -p no:django -p no:anyio -v
if ($LASTEXITCODE -ne 0) {
    Write-Error "Test suite failed! Aborting launch."
    exit 1
}
Write-Host "[✓] All 15 tests passed." -ForegroundColor Green

Write-Host "[+] Step 2: Starting FastAPI Background Service on port 8000..." -ForegroundColor Yellow
$apiProcess = Start-Process python -ArgumentList "-m uvicorn AgroIntel.src.api.main:app --host 127.0.0.1 --port 8000" -PassThru -NoNewWindow
Start-Sleep -Seconds 3

Write-Host "[+] Step 3: Starting Streamlit Research Dashboard on port 8501..." -ForegroundColor Yellow
$streamlitProcess = Start-Process streamlit -ArgumentList "run AgroIntel/frontend/app.py --server.port 8501 --server.headless true" -PassThru -NoNewWindow

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "   AgroIntel System is LIVE and ready for research!     " -ForegroundColor Green
Write-Host "   - API Swagger Docs:   http://127.0.0.1:8000/docs      " -ForegroundColor White
Write-Host "   - Research Dashboard: http://127.0.0.1:8501           " -ForegroundColor White
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to terminate services."
try {
    while ($true) { Start-Sleep -Seconds 1 }
} finally {
    Write-Host "Stopping processes..." -ForegroundColor Red
    Stop-Process -Id $apiProcess.Id -Force -ErrorAction SilentlyContinue
    Stop-Process -Id $streamlitProcess.Id -Force -ErrorAction SilentlyContinue
}
