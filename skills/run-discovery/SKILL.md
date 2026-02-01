---
name: run-discovery
description: Run the Discovery Engine in parallel mode for maximum speed
---

# Run Discovery Skill

Run the Discovery Engine using **3 parallel sessions** for maximum speed.

> **IMPORTANT:** Always run Discovery in parallel by timeframe (H1, H4, D1) to achieve 3x speedup.

## 1. Verify Environment

Ensure MT5 is running and dependencies are installed.

```powershell
python DiscoveryEngine/health_check.py
```

## 2. Run 3 Parallel Sessions

Open 3 terminals and run simultaneously:

**Terminal 1 (H1):**
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H1
```

**Terminal 2 (H4):**
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H4
```

**Terminal 3 (D1):**
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe D1
```

## 3. With Backtest Validation

To include Strategy Factory backtest validation, add `--run-backtest`:

```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H1 --run-backtest
```

## 4. Run All Timeframes

To run all timeframes (H1, H4, D1) sequentially for a category:

```powershell
python execution/run_discovery.py --category spot_fx_tier1
```

## Output

The script automatically prints a metrics summary including:
- Total candidates, win rate, profit factor, trade count
- Per-symbol breakdown
- Backtest results (if `--run-backtest` used)

## Output Files
- Discovery: `DiscoveryEngine/database/volume_analysis_{category}_{timeframe}.json`
- Candidates: `StrategyFactory/candidates/discovery_candidates_{category}_{timeframe}.json`
- Backtest: `StrategyFactory/reports/backtest_results_{category}_{timeframe}.json`
