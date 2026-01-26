---
description: Run 4-stage NNFX discovery for Commodities (XAUG26, XAUJ26, USOILH26) across H1, H4, and D1 timeframes.
---

# Commodities Discovery Pipeline

Run the comprehensive 4-stage NNFX discovery for Commodities across **H1, H4, and D1** timeframes.

**Symbols (3):** XAUG26, XAUJ26, USOILH26

## Prerequisites
- MT5 terminal running
- Python environment activated

## Steps

This workflow uses the automated category wrapper to run discovery sequentially for all timeframes.

// turbo
1. Run Discovery (H1, H4, D1):
```powershell
python execution/run_ftmo_category_discovery.py --category commodities --skip-factory
```
> **Note:** The `--skip-factory` flag restricts this to Discovery only. Remove it to automatically proceed to Strategy Factory generation.

// turbo
2. View results:
```powershell
Get-ChildItem DiscoveryEngine/database/*commodities*.json | Sort-Object LastWriteTime -Descending | Select-Object Name, Length, LastWriteTime
```
