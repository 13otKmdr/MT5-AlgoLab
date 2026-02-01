---
name: forex-majors-pipeline
description: Automated end-to-end pipeline from Discovery to Optimization to Execution
---

# Forex Majors Pipeline Skill

Run the entire end-to-end process automatically for a specific timeframe. Connects Discovery Engine output directly to Strategy Factory input.

> **Tip**: This is the "One Button" solution for generating optimized portfolios.

## Workflow Capabilities

1. **Runs Discovery Scan**: Finds best robust strategies for 28 pairs (resumes if interrupted)
2. **Generates Portfolio**: Selects top strategy per pair and creates optimized portfolios
3. **Runs Strategy Factory**: Backtests the new portfolio and generates a performance report

## Execution Commands

Run in 3 separate terminals for full parallel speed:

### Terminal 1 (H1 Pipeline)
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H1 --run-backtest
```

### Terminal 2 (H4 Pipeline)
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H4 --run-backtest
```

### Terminal 3 (D1 Pipeline)
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe D1 --run-backtest
```

## After Completion

Once all 3 pipelines finish, you will have validated strategy candidates ready for portfolio generation.

### View Results
```powershell
python execution/show_discovery_results.py --days 7
```

## Output Files

- `DiscoveryEngine/database/volume_analysis_spot_fx_tier1_{timeframe}.json`
- `StrategyFactory/candidates/discovery_candidates_spot_fx_tier1_{timeframe}.json`
- `StrategyFactory/reports/backtest_results_spot_fx_tier1_{timeframe}.json`
