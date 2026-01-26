---
description: Run 4-stage NNFX discovery for Crypto (BTCF26) across H1, H4, and D1 timeframes.
---

# Crypto Discovery Pipeline

Run the comprehensive 4-stage NNFX discovery for Crypto across **H1, H4, and D1** timeframes.

**Symbols (1):** BTCF26

## Prerequisites
- MT5 terminal running
- Python environment activated

## Steps

This workflow uses the automated category wrapper to run discovery sequentially for all timeframes.

// turbo
1. Run Discovery (H1, H4, D1):
```powershell
python execution/run_ftmo_category_discovery.py --category crypto --skip-factory
```
> **Note:** The `--skip-factory` flag restricts this to Discovery only. Remove it to automatically proceed to Strategy Factory generation.

// turbo
2. View results:
```powershell
Get-ChildItem DiscoveryEngine/database/*crypto*.json | Sort-Object LastWriteTime -Descending | Select-Object Name, Length, LastWriteTime
```
