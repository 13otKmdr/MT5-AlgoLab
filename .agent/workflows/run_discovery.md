---
description: Automated workflow for running the Discovery Engine in parallel
---

# Run Discovery Engine (Parallel Mode)

This workflow runs the Discovery Engine using **3 parallel sessions** for maximum speed.

> [!IMPORTANT]
> Always run Discovery in parallel by timeframe (H1, H4, D1) to achieve 3x speedup.

## 1. Verify Environment
Ensure MT5 is running and dependencies are installed.
```powershell
python DiscoveryEngine/health_check.py
```

## 2. Run 3 Parallel Sessions
Open 3 terminals (or use this agent to launch all 3):

**Terminal 1 (H1):**
// turbo
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H1
```

**Terminal 2 (H4):**
// turbo
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H4
```

**Terminal 3 (D1):**
// turbo
```powershell
python execution/run_discovery.py --category spot_fx_tier1 --timeframe D1
```

## Available Categories

| Category | Symbols |
|----------|---------|
| `crypto` | BTCF26 |
| `commodities` | XAUG26, XAUJ26, USOILH26 |
| `indices` | US500H26, US100H26, US30H26 |
| `spot_fx_tier1` | EURUSD, AUDUSD, USDCAD, + 13 more |
| `spot_fx_tier2` | GBPAUD, GBPCAD, GBPJPY, + 9 more |
| `spot_fx_tier3` | EURNOK, USDZAR, USDNOK |
| `spot_fx_tier4` | USDMXN |

## Output

The script automatically prints a metrics summary including:
- Total candidates found
- Win rate, profit factor, trade count
- Per-symbol breakdown
- Backtest results (if `--run-backtest` used)

### Output Files

- Discovery: `DiscoveryEngine/database/volume_analysis_{category}_{timeframe}.json`
- Candidates: `StrategyFactory/candidates/discovery_candidates_{category}_{timeframe}.json`
- Backtest: `StrategyFactory/reports/backtest_results_{category}_{timeframe}.json`

## With Backtest Validation

To run discovery with Strategy Factory backtesting:
```powershell
python execution/run_discovery.py --category crypto --run-backtest
```

## Advanced: Single Symbol

```powershell
python execution/run_discovery.py --symbol EURUSD.sim --timeframe H4
```
