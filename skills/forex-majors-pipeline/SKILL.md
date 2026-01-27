---
name: forex-majors-pipeline
description: Automated end-to-end pipeline from Discovery to Optimization to Execution
---

# Forex Majors Pipeline Skill

Run the entire end-to-end process automatically for a specific timeframe. Connects Discovery Engine output directly to Strategy Factory input.

> **Tip**: This is the "One Button" solution for generating optimized portfolios.

## Workflow Capabilities

1. **Runs Discovery Scan**: Finds best robust strategies for 28 pairs (resumes if interrupted)
2. **Generates Portfolio**: Selects top strategy per pair and creates `Forex_Majors_{TF}.json`
3. **Runs Strategy Factory**: Backtests the new portfolio and generates a performance report

## Execution Commands

Run in 3 separate terminals for full parallel speed:

### Terminal 1 (H1 Pipeline)
```powershell
python execution/run_pipeline.py --timeframe H1
```

### Terminal 2 (H4 Pipeline)
```powershell
python execution/run_pipeline.py --timeframe H4
```

### Terminal 3 (D1 Pipeline)
```powershell
python execution/run_pipeline.py --timeframe D1
```

## After Completion

Once all 3 pipelines finish, you will have 3 ready-to-trade portfolios in `StrategyFactory/portfolios/`.

### Merge Final Reports
```powershell
python execution/merge_portfolio_results.py
```

## Output Files

- `StrategyFactory/portfolios/Forex_Majors_H1.json`
- `StrategyFactory/portfolios/Forex_Majors_H4.json`
- `StrategyFactory/portfolios/Forex_Majors_D1.json`
- `StrategyFactory/reports/portfolio_performance_[TF].json`
