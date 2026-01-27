---
name: run-optimization
description: Run strategy optimization with grid search
---

# Run Optimization Skill

Use this skill to perform grid search optimization on a specific strategy configuration.

## Steps

### 1. Configure Optimization Range

Edit `StrategyFactory/run_optimization.py` to set the parameter grid:

```python
param_grid = {
    'stop_loss': [1.0, 1.5, 2.0],  # ATR multipliers
    'take_profit': [1.0, 1.5, 2.0, 2.5],
    'indicator_period': [10, 14, 20, 28]
}
```

### 2. Run Optimization Script

```powershell
python StrategyFactory/run_optimization.py
```

### 3. Review Validation Report

The script calculates In-Sample vs Out-of-Sample performance:

```powershell
Get-ChildItem StrategyFactory/reports/optimization_*.json | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | Get-Content
```

## Robustness Criteria

A strategy PASSES optimization only if:
1. **OOS Profit** > 0
2. **Sharpe Difference** (IS vs OOS) < 20%
3. **Stability Score** > 0.7

## Output

- `StrategyFactory/reports/optimization_[timestamp].json`
- Contains best parameters and performance metrics
