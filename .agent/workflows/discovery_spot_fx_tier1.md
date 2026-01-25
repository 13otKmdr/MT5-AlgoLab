---
description: Run 4-stage NNFX discovery for Spot FX Tier 1 (16 major pairs)
---

# Spot FX Tier 1 Discovery Pipeline

Run the complete 4-stage NNFX discovery for Spot FX Tier 1 on H1 timeframe.

**Symbols (16):** EURUSD, AUDUSD, USDCAD, USDCHF, NZDUSD, AUDCAD, USDSEK, AUDCHF, CADCHF, EURAUD, EURCAD, EURCHF, EURNZD, EURSEK, NZDCAD, NZDCHF

## Prerequisites
- MT5 terminal running
- Python environment activated

## Steps

// turbo
1. Health check:
```powershell
python DiscoveryEngine/health_check.py
```

2. Stage 1 - Trigger Analysis:
```powershell
python DiscoveryEngine/main_trigger_analyzer.py --config trigger_analyzer_spot_fx_tier1_H1
```

3. Stage 2 - Confirmation Analysis:
```powershell
python DiscoveryEngine/main_confirmation_analyzer.py --config confirmation_analyzer_spot_fx_tier1_H1
```

4. Stage 3 - Baseline Analysis:
```powershell
python DiscoveryEngine/main_baseline_analyzer.py --config baseline_analyzer_spot_fx_tier1_H1
```

5. Stage 4 - Volume Analysis:
```powershell
python DiscoveryEngine/main_volume_analyzer.py --config volume_analyzer_spot_fx_tier1_H1
```

// turbo
6. View results:
```powershell
Get-ChildItem DiscoveryEngine/database/*spot_fx_tier1*.json | Sort-Object LastWriteTime -Descending | Select-Object Name, Length, LastWriteTime
```

## Output Files
- `trigger_analysis_spot_fx_tier1_H1.json`
- `confirmation_analysis_spot_fx_tier1_H1.json`
- `baseline_analysis_spot_fx_tier1_H1.json`
- `volume_analysis_spot_fx_tier1_H1.json`

## Scoring Configuration
- Stage 1-2: `signal_weighted_score` (favors more signals)
- Stage 3-4: `average_score` (balanced)
- All results saved (`top_n_per_symbol: 0`)
