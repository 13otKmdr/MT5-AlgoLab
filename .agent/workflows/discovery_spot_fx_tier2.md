---
description: Run 4-stage NNFX discovery for Spot FX Tier 2 (20 pairs with JPY/GBP) across H1, H4, and D1 timeframes.
---

# Spot FX Tier 2 Discovery Pipeline

Run the comprehensive 4-stage NNFX discovery for Spot FX Tier 2 across **H1, H4, and D1** timeframes.

**Symbols (20):** AUDJPY.sim, CADJPY.sim, CHFJPY.sim, EURGBP.sim, EURJPY.sim, GBPJPY.sim, NZDJPY.sim, USDJPY.sim, GBPAUD.sim, GBPCAD.sim, GBPCHF.sim, GBPNZD.sim, AUDNZD.sim, EUREUR.sim, GBPUSD.sim, EURGBP.sim, EURJPY.sim, GBPJPY.sim, NZDJPY.sim, USDJPY.sim

## Prerequisites
- MT5 terminal running
- Python environment activated

## Steps

This workflow uses the automated category wrapper to run discovery sequentially for all timeframes.

// turbo
1. Run Discovery (H1, H4, D1):
```powershell
python execution/run_ftmo_category_discovery.py --category spot_fx_tier2
```
> **Note:** The `--skip-factory` flag restricts this to Discovery only. Remove it to automatically proceed to Strategy Factory generation.

// turbo
2. View results:
```powershell
Get-ChildItem DiscoveryEngine/database/*spot_fx_tier2*.json | Sort-Object LastWriteTime -Descending | Select-Object Name, Length, LastWriteTime
```