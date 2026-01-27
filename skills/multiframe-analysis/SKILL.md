---
name: multiframe-analysis
description: Run discovery and portfolio verification across multiple timeframes (M5 to D1)
---

# Multi-Timeframe Analysis Skill

Extend Discovery and Portfolio Validation across the temporal dimension.

## Target Timeframes

- M5, M15, M30, H1, H4, D1

## Steps

### 1. Prepare Timeframe List

Identify which timeframes to analyze based on your trading style:
- **Scalping**: M5, M15, M30
- **Intraday**: M30, H1, H4
- **Swing**: H1, H4, D1

### 2. Execute Discovery Loop

For each timeframe:

```powershell
# Update config to target timeframe, then run:
python DiscoveryEngine/main_nnfx.py
```

Log best candidates from each timeframe.

### 3. Execute Portfolio Stress Test

For each timeframe:

```powershell
python Analysis/portfolio_simulator.py --timeframe [TF]
```

Verify if the "Portfolio Effect" (Risk Reduction) holds true at lower timeframes (correlation often increases in lower TFs).

### 4. Consolidate Report

Identify the "Golden Timeframe" where:
- **Sharpe Ratio** is maximized
- **Drawdown** is minimized

## Analysis Tips

| Timeframe | Considerations |
|-----------|----------------|
| M5/M15 | Higher transaction costs, more noise |
| H1 | Balance of signals and cost |
| H4/D1 | Fewer signals but cleaner |

## Output

- `output/multiframe_analysis_report.md`
- Best performing timeframe identified
