---
name: ftmo-discovery
description: Run FTMO 7-category discovery pipeline on VPS
---

# FTMO Discovery Skill

Run the complete NNFX discovery pipeline for all 7 FTMO asset categories across **H1, H4, and D1** timeframes.

## Prerequisites
- MT5 terminal running with FTMO account logged in
- Environment variable `FTMO_ENV=production` set (or use env_config.json)
- Latest code pulled from git

## Quick Start

```powershell
# Verify environment
python execution/switch_environment.py --status

# Run health check
python DiscoveryEngine/health_check.py

# Run a category
python execution/run_ftmo_category_discovery.py --category crypto
```

## All Categories

| Category | Command | Symbols |
|----------|---------|---------|
| **Crypto** | `--category crypto` | BTCF26 (1) |
| **Commodities** | `--category commodities` | XAUG26, XAUJ26, USOILH26 (3) |
| **Indices** | `--category indices` | US500H26, US100H26, US30H26 (3) |
| **Spot FX Tier 1** | `--category spot_fx_tier1` | 16 major pairs |
| **Spot FX Tier 2** | `--category spot_fx_tier2` | 20 JPY/GBP pairs |
| **Spot FX Tier 3** | `--category spot_fx_tier3` | EURNOK, USDZAR, USDNOK (3) |
| **Spot FX Tier 4** | `--category spot_fx_tier4` | USDMXN (1) |

## Running All Categories

```powershell
# Run sequentially (one by one)
python execution/run_ftmo_category_discovery.py --category crypto
python execution/run_ftmo_category_discovery.py --category commodities
python execution/run_ftmo_category_discovery.py --category indices
python execution/run_ftmo_category_discovery.py --category spot_fx_tier1
python execution/run_ftmo_category_discovery.py --category spot_fx_tier2
python execution/run_ftmo_category_discovery.py --category spot_fx_tier3
python execution/run_ftmo_category_discovery.py --category spot_fx_tier4
```

## Parallel Execution (Faster)

For faster execution, run categories in parallel terminals (7 windows).

## Single Timeframe Mode

```powershell
python execution/run_ftmo_category_discovery.py --category crypto --timeframe H1
```

## Skip Strategy Factory

To run discovery only (no backtesting):

```powershell
python execution/run_ftmo_category_discovery.py --category crypto --skip-factory
```

## View Results

```powershell
Get-ChildItem DiscoveryEngine/database/*analysis*.json | Sort-Object LastWriteTime -Descending | Select-Object -First 20 Name, Length, LastWriteTime
```
