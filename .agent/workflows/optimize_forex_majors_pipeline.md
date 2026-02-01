---
description: Automated Pipeline: Discovery -> Optimization -> Execution
---

# Automated Optimization Pipeline (Forex Majors)

This workflow runs the entire end-to-end discovery and backtesting process for forex majors.

> [!TIP]
> This is the "One Button" solution for generating optimized portfolios.

## Workflow Capability
1. **Runs Discovery Scan**: Finds best robust strategies for forex pairs
2. **Generates Candidates**: Selects top strategies and creates candidate files
3. **Runs Strategy Factory**: Backtests the candidates and generates performance reports (optional)

## Execution Commands
Run these in 3 separate terminals (or agents) for full parallel speed:

**Terminal 1 (H1 Pipeline):**
// turbo
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H1 --run-backtest
```

**Terminal 2 (H4 Pipeline):**
// turbo
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H4 --run-backtest
```

**Terminal 3 (D1 Pipeline):**
// turbo
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe D1 --run-backtest
```

## Additional Categories

For complete coverage, run additional forex tiers:

```powershell
# Tier 2
python execution/run_discovery.py --category spot_fx_tier2 --run-backtest

# Tier 3
python execution/run_discovery.py --category spot_fx_tier3 --run-backtest

# Tier 4
python execution/run_discovery.py --category spot_fx_tier4 --run-backtest
```

## Output

The script automatically prints a metrics summary including:
- Total candidates found
- Win rate, profit factor, trade count
- Per-symbol breakdown
- Backtest results

**Output files:**
- Discovery: `DiscoveryEngine/database/volume_analysis_{category}_{timeframe}.json`
- Candidates: `StrategyFactory/candidates/discovery_candidates_{category}_{timeframe}.json`
- Backtest: `StrategyFactory/reports/backtest_results_{category}_{timeframe}.json`
