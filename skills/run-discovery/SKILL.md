---
name: run-discovery
description: Run the Discovery Engine in parallel mode for maximum speed
---

# Run Discovery Skill

Run the Discovery Engine using **3 parallel sessions** for maximum speed.

> **IMPORTANT:** Always run Discovery in parallel by timeframe (H1, H4, D1) to achieve 3x speedup.

## 1. Verify Environment

Ensure MT5 is running and dependencies are installed.

```powershell
python DiscoveryEngine/health_check.py
```

## 2. Run 3 Parallel Sessions

Open 3 terminals and run simultaneously:

**Terminal 1 (H1):**
```powershell
python execution/run_5stage_discovery.py --timeframe H1
```

**Terminal 2 (H4):**
```powershell
python execution/run_5stage_discovery.py --timeframe H4
```

**Terminal 3 (D1):**
```powershell
python execution/run_5stage_discovery.py --timeframe D1
```

## 3. Merge Results

After all sessions complete, merge into unified database:

```powershell
python execution/merge_candidates.py
```

## 4. Generate Portfolios

Create optimized portfolios per timeframe:

```powershell
python execution/generate_portfolios.py
```

## 5. Execute and Verify

Run backtests on the generated portfolios:

```powershell
python execution/run_optimized_portfolio.py
```

## Config Files
- `DiscoveryEngine/config/trigger_analyzer_H1.json` - H1 trigger stage
- `DiscoveryEngine/config/confirmation_analyzer_H1.json` - H1 confirmation stage
- (Similar configs for H4, D1 timeframes)

## Output Files
- `DiscoveryEngine/database/nnfx_candidates_H1.json`
- `DiscoveryEngine/database/nnfx_candidates_H4.json`
- `DiscoveryEngine/database/nnfx_candidates_D1.json`
- `DiscoveryEngine/database/nnfx_candidates.json` (merged)
