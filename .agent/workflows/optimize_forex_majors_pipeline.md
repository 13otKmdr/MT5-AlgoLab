---
description: Automated Pipeline: Discovery -> Optimization -> Execution
---

# Automated Optimization Pipeline (Forex Majors)

This workflow runs the entire end-to-end process automatically for a specific timeframe. It connects the Discovery Engine output directly to the Strategy Factory input.

> [!TIP]
> This is the "One Button" solution for generating optimized portfolios.

## Workflow Capability
1.  **Runs Discovery Scan**: Finds best robust strategies for 28 pairs. (Resumes if interrupted).
2.  **Generates Portfolio**: Selects top strategy per pair and creates `Forex_Majors_{TF}.json`.
3.  **Runs Strategy Factory**: Backtests the new portfolio and generates a performance report.

## Execution Commands
Run these in 3 separate terminals (or agents) for full parallel speed:

**Terminal 1 (H1 Pipeline):**
// turbo
```powershell
cd c:\Users\jaredking\dev.win\AlgoLab\MT5-AlgoLab
python execution/run_pipeline.py --timeframe H1
```

**Terminal 2 (H4 Pipeline):**
// turbo
```powershell
cd c:\Users\jaredking\dev.win\AlgoLab\MT5-AlgoLab
python execution/run_pipeline.py --timeframe H4
```

**Terminal 3 (D1 Pipeline):**
// turbo
```powershell
cd c:\Users\jaredking\dev.win\AlgoLab\MT5-AlgoLab
python execution/run_pipeline.py --timeframe D1
```

## After Completion
Once all 3 pipelines finish, you will have 3 ready-to-trade portfolios in `StrategyFactory/portfolios/`.

You can merge the final reports:
```powershell
python execution/merge_portfolio_results.py
```
