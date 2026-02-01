---
description: Run NNFX discovery for any asset category and timeframe
---

# Unified Discovery Pipeline

Single entry point for all NNFX 4-stage discovery workflows.

## Prerequisites
- MT5 terminal running
- Python environment activated

## Quick Start

```powershell
# Full discovery for a category (all timeframes: H1, H4, D1)
python execution/run_discovery.py --category crypto

# Specific timeframe only
python execution/run_discovery.py --category crypto --timeframe H1

# With Strategy Factory backtest validation
python execution/run_discovery.py --category crypto --run-backtest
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

## Advanced: Single Symbol

```powershell
python execution/run_discovery.py --symbol EURUSD.sim --timeframe H4
```

## DO NOT USE

The following legacy discovery scripts are deprecated. Always use `run_discovery.py`:
- ~~5-stage discovery script~~
- ~~FTMO-specific discovery script~~
- ~~Pipeline automation script~~
- ~~Category sequence script~~
