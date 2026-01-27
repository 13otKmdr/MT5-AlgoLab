---
description: Run FTMO 7-category discovery pipeline on VPS
---

# FTMO Category Discovery Pipeline

Run the complete NNFX discovery pipeline for all 7 FTMO asset categories across **H1, H4, and D1** timeframes.

## Prerequisites
- MT5 terminal running with FTMO account logged in
- Environment variable `FTMO_ENV=production` set
- Latest code pulled from git

## Steps

// turbo
1. Verify environment is set:
```powershell
python -c "import os; print('FTMO_ENV:', os.environ.get('FTMO_ENV', 'NOT SET - run: $env:FTMO_ENV=\"production\"'))"
```

// turbo
2. Run health check:
```powershell
python DiscoveryEngine/health_check.py
```

3. Run Crypto category (1 symbol - BTCF26):
```powershell
python execution/run_ftmo_category_discovery.py --category crypto
```

4. Run Commodities category (3 symbols - XAUG26, XAUJ26, USOILH26):
```powershell
python execution/run_ftmo_category_discovery.py --category commodities
```

5. Run Indices category (3 symbols - US500H26, US100H26, US30H26):
```powershell
python execution/run_ftmo_category_discovery.py --category indices
```

6. Run Spot FX Tier 1 (16 symbols):
```powershell
python execution/run_ftmo_category_discovery.py --category spot_fx_tier1
```

7. Run Spot FX Tier 2 (20 symbols):
```powershell
python execution/run_ftmo_category_discovery.py --category spot_fx_tier2
```

8. Run Spot FX Tier 3 (3 symbols):
```powershell
python execution/run_ftmo_category_discovery.py --category spot_fx_tier3
```

9. Run Spot FX Tier 4 (1 symbol):
```powershell
python execution/run_ftmo_category_discovery.py --category spot_fx_tier4
```

// turbo
10. Report Results:
```powershell
# Crypto
python execution/report_discovery_metrics.py --category crypto --timeframe H1
python execution/report_discovery_metrics.py --category crypto --timeframe H4
python execution/report_discovery_metrics.py --category crypto --timeframe D1

# Commodities
python execution/report_discovery_metrics.py --category commodities --timeframe H1
python execution/report_discovery_metrics.py --category commodities --timeframe H4
python execution/report_discovery_metrics.py --category commodities --timeframe D1

# Indices
python execution/report_discovery_metrics.py --category indices --timeframe H1
python execution/report_discovery_metrics.py --category indices --timeframe H4
python execution/report_discovery_metrics.py --category indices --timeframe D1

# Spot FX Tier 1
python execution/report_discovery_metrics.py --category spot_fx_tier1 --timeframe H1
python execution/report_discovery_metrics.py --category spot_fx_tier1 --timeframe H4
python execution/report_discovery_metrics.py --category spot_fx_tier1 --timeframe D1

# Spot FX Tier 2
python execution/report_discovery_metrics.py --category spot_fx_tier2 --timeframe H1
python execution/report_discovery_metrics.py --category spot_fx_tier2 --timeframe H4
python execution/report_discovery_metrics.py --category spot_fx_tier2 --timeframe D1

# Spot FX Tier 3
python execution/report_discovery_metrics.py --category spot_fx_tier3 --timeframe H1
python execution/report_discovery_metrics.py --category spot_fx_tier3 --timeframe H4
python execution/report_discovery_metrics.py --category spot_fx_tier3 --timeframe D1

# Spot FX Tier 4
python execution/report_discovery_metrics.py --category spot_fx_tier4 --timeframe H1
python execution/report_discovery_metrics.py --category spot_fx_tier4 --timeframe H4
python execution/report_discovery_metrics.py --category spot_fx_tier4 --timeframe D1
```

## Parallel Execution (Faster)

For faster execution, run categories 3-9 in parallel terminals:
- Open 7 terminal windows
- Run one category command per window
- All categories can run simultaneously

## Single Category Mode

To run a specific category only:
```powershell
python execution/run_ftmo_category_discovery.py --category <category_name> --timeframe <H1|H4|D1>
```

Categories: `crypto`, `commodities`, `indices`, `spot_fx_tier1`, `spot_fx_tier2`, `spot_fx_tier3`, `spot_fx_tier4`

## Skip Strategy Factory

To run discovery only (no backtesting):
```powershell
python execution/run_ftmo_category_discovery.py --category crypto --skip-factory
```
