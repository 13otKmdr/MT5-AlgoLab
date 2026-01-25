---
description: Run 4-stage NNFX discovery for Spot FX Tier 2 (20 pairs with JPY/GBP)
---

# Spot FX Tier 2 Discovery Pipeline

Run the complete 4-stage NNFX discovery for Spot FX Tier 2 on H1 timeframe.

**Symbols (20):** USDJPY, GBPUSD, EURJPY, GBPJPY, EURGBP, USDSGD, USDPLN, USDHUF, USDCZK, USDCNH, AUDJPY, AUDNZD, CADJPY, CHFJPY, EURCZK, EURHUF, EURPLN, GBPAUD, GBPCAD, GBPCHF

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
python DiscoveryEngine/main_trigger_analyzer.py --config trigger_analyzer_spot_fx_tier2_H1
```

3. Stage 2 - Confirmation Analysis:
```powershell
python DiscoveryEngine/main_confirmation_analyzer.py --config confirmation_analyzer_spot_fx_tier2_H1
```

4. Stage 3 - Baseline Analysis:
```powershell
python DiscoveryEngine/main_baseline_analyzer.py --config baseline_analyzer_spot_fx_tier2_H1
```

5. Stage 4 - Volume Analysis:
```powershell
python DiscoveryEngine/main_volume_analyzer.py --config volume_analyzer_spot_fx_tier2_H1
```

// turbo
6. View results:
```powershell
Get-ChildItem DiscoveryEngine/database/*spot_fx_tier2*.json | Sort-Object LastWriteTime -Descending | Select-Object Name, Length, LastWriteTime
```

## Output Files
- `trigger_analysis_spot_fx_tier2_H1.json`
- `confirmation_analysis_spot_fx_tier2_H1.json`
- `baseline_analysis_spot_fx_tier2_H1.json`
- `volume_analysis_spot_fx_tier2_H1.json`

## Scoring Configuration
- Stage 1-2: `signal_weighted_score` (favors more signals)
- Stage 3-4: `average_score` (balanced)
- All results saved (`top_n_per_symbol: 0`)
