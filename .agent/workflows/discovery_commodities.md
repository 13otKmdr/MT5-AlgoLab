---
description: Run 4-stage NNFX discovery for Commodities (XAUG26, XAUJ26, USOILH26)
---

# Commodities Discovery Pipeline

Run the complete 4-stage NNFX discovery for Commodities group on H1 timeframe.

**Symbols:** XAUG26, XAUJ26, USOILH26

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
python DiscoveryEngine/main_trigger_analyzer.py --config trigger_analyzer_commodities_H1
```

3. Stage 2 - Confirmation Analysis:
```powershell
python DiscoveryEngine/main_confirmation_analyzer.py --config confirmation_analyzer_commodities_H1
```

4. Stage 3 - Baseline Analysis:
```powershell
python DiscoveryEngine/main_baseline_analyzer.py --config baseline_analyzer_commodities_H1
```

5. Stage 4 - Volume Analysis:
```powershell
python DiscoveryEngine/main_volume_analyzer.py --config volume_analyzer_commodities_H1
```

// turbo
6. View results:
```powershell
Get-ChildItem DiscoveryEngine/database/*commodities*.json | Sort-Object LastWriteTime -Descending | Select-Object Name, Length, LastWriteTime
```

## Output Files
- `trigger_analysis_commodities_H1.json`
- `confirmation_analysis_commodities_H1.json`
- `baseline_analysis_commodities_H1.json`
- `volume_analysis_commodities_H1.json`

## Scoring Configuration
- Stage 1-2: `signal_weighted_score` (favors more signals)
- Stage 3-4: `average_score` (balanced)
- All results saved (`top_n_per_symbol: 0`)
