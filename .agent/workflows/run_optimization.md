---
description: Automated workflow for running strategy optimization
---

# Run Strategy Optimization

This workflow performs a grid search optimization on a specific strategy configuration.

1. **Configure Optimization Range**
   Edit `StrategyFactory/run_optimization.py` to set the parameter grid.
   // turbo
   ```powershell
   Write-Host "Please edit StrategyFactory/run_optimization.py parameter grid if needed."
   ```

2. **Run Optimization Script**
   Execute the optimization runner.
   // turbo
   ```powershell
   python StrategyFactory/run_optimization.py
   ```

3. **Validation Report**
   The script calculates In-Sample vs Out-of-Sample performance. Check the logs.
   // turbo
   ```powershell
   Get-ChildItem StrategyFactory/reports/optimization_*.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | Get-Content
   ```
