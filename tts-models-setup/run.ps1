# MuseSynther model download: run from tts-models-setup, downloads Qwen3-TTS into models/

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "=== MuseSynther model setup ===" -ForegroundColor Cyan
Write-Host ""

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Error: python not found. Install Python and add it to PATH." -ForegroundColor Red
    exit 1
}

Write-Host "Checking Python deps..." -ForegroundColor Yellow
$pipCheck = python -c "import requests, tqdm" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing deps: pip install -r requirements.txt" -ForegroundColor Yellow
    pip install -r requirements.txt
}

Write-Host ""
Write-Host "Downloading models..." -ForegroundColor Green
python download_models.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Models saved to: $PWD\models" -ForegroundColor Green
    Write-Host "Copy models/ to MuseSynther app data dir or use in-app download." -ForegroundColor Cyan
} else {
    exit 1
}
