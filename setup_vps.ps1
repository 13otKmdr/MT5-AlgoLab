<#
.SYNOPSIS
Sets up the VPS environment for the AlgoLab Portfolio Executor

.DESCRIPTION
Installs Python dependencies and verifies environment readiness.
Run this as Administrator.

.EXAMPLE
.\setup_vps.ps1
#>

Write-Host "🔧 AlgoLab VPS Setup" -ForegroundColor Cyan
Write-Host "============================="

# 1. Check Python
$PythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Error "❌ Python is not installed or not in PATH."
    Write-Host "   Please install Python 3.10+ from python.org and check 'Add to PATH'."
    exit 1
}
Write-Host "✅ Python Found: $PythonVersion" -ForegroundColor Green

# 2. Check Pip
if (-not (Get-Command pip -ErrorAction SilentlyContinue)) {
    Write-Error "❌ Pip is not found."
    exit 1
}

# 3. Install Dependencies
Write-Host "`n📦 Installing dependencies from requirements.txt..." -ForegroundColor Yellow
pip install -r "$PSScriptRoot\requirements.txt"

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Dependencies installed successfully." -ForegroundColor Green
}
else {
    Write-Error "❌ Failed to install dependencies."
    exit 1
}

# 4. Check Config
$ConfigPath = "$PSScriptRoot\output"
if (-not (Test-Path $ConfigPath)) {
    Write-Warning "⚠️  'output' directory not found. Ensure portfolio config files are present."
}
else {
    $Configs = Get-ChildItem "$ConfigPath\discovery_portfolio_*.json"
    if ($Configs) {
        Write-Host "✅ Portfolio Config Found: $($Configs[0].Name)" -ForegroundColor Green
    }
    else {
        Write-Warning "⚠️  No portfolio config json found in output/."
    }
}

Write-Host "`n🎉 Setup Complete! You can now run '.\run_portfolio.ps1'" -ForegroundColor Cyan
Write-Host "   (Press Enter to Exit)"
Read-Host
