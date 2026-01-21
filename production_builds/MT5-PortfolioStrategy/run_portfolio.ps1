<#
.SYNOPSIS
Launches the 23-Pair Multi-Strategy Portfolio Executor

.DESCRIPTION
Sets up the environment and runs the Python executor with the latest portfolio config.
Run with -Live switch to enable real trading.

.EXAMPLE
.\run_portfolio.ps1
 Runs in Dry-Run (Paper) mode.

.EXAMPLE
.\run_portfolio.ps1 -Live
 Runs in Live Trading mode.
#>
param (
    [switch]$Live
)

# Set PYTHONPATH to include project root
$env:PYTHONPATH = "$PSScriptRoot;$PSScriptRoot\DiscoveryEngine"

# Find latest portfolio config
$LatestConfig = Get-ChildItem -Path "$PSScriptRoot\output\discovery_portfolio_*.json" | Sort-Object LastWriteTime -Descending | Select-Object -First 1

if (-not $LatestConfig) {
    Write-Error "No portfolio configuration found in output/!"
    exit 1
}

Write-Host "[LAUNCH] Launching Portfolio Executor..." -ForegroundColor Cyan
Write-Host "[CONFIG] Config: $($LatestConfig.Name)" -ForegroundColor Gray

$Args = @("portfolio/executor.py", "--config", $LatestConfig.FullName)

if ($Live) {
    Write-Host "[WARNING] LIVE TRADING ENABLED - REAL ORDERS WILL BE SENT [WARNING]" -ForegroundColor Red
    $Args += "--live"
}
else {
    Write-Host "[INFO] Dry-Run Mode (Paper Trading)" -ForegroundColor Green
}

python @Args
