---
description: Run 4-stage NNFX discovery for Spot FX Tier 1 (16 major pairs) across H1, H4, and D1 timeframes.
---

# Spot FX Tier 1 Discovery Pipeline

Run the comprehensive 4-stage NNFX discovery for Spot FX Tier 1 across **H1, H4, and D1** timeframes.

**Symbols (16):** EURUSD.sim, AUDUSD.sim, USDCAD.sim, USDCHF.sim, NZDUSD.sim, AUDCAD.sim, USDSEK.sim, AUDCHF.sim, CADCHF.sim, EURAUD.sim, EURCAD.sim, EURCHF.sim, EURNZD.sim, EURSEK.sim, NZDCAD.sim, NZDCHF.sim

## Prerequisites
- MT5 terminal running
- Python environment activated
- FTMO environment variable set (optional but recommended for VPS)

## Steps

This workflow uses the automated category wrapper to run discovery sequentially for all timeframes.

// turbo
1. Run Discovery (H1, H4, D1):
```powershell
python execution/run_ftmo_category_discovery.py --category spot_fx_tier1
```
> **Note:** The `--skip-factory` flag restricts this to Discovery only. Remove it to automatically proceed to Strategy Factory generation.

// turbo
2. View results:
```powershell
Get-ChildItem DiscoveryEngine/database/*spot_fx_tier1*.json | Sort-Object LastWriteTime -Descending | Select-Object Name, Length, LastWriteTime
```

## Output Files
- `DiscoveryEngine/database/volume_analysis_spot_fx_tier1_H1.json`
- `DiscoveryEngine/database/volume_analysis_spot_fx_tier1_H4.json`
- `DiscoveryEngine/database/volume_analysis_spot_fx_tier1_D1.json`