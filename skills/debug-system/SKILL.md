---
name: debug-system
description: Systematic protocols for diagnosing and fixing Discovery Engine issues
---

# Debug System Skill

Use this skill when the Discovery Engine fails to run, returns empty results, or crashes.

## 1. The "Golden Rule" of Debugging
**Always run the health check first.**
```bash
python DiscoveryEngine/health_check.py --mode all
```

## 2. Common Scenarios & Fixes


### Scenario B: `DATA FLOW: FAILED` (or Empty Results)
**Symptoms:** Heartbeat OK, but `[0/n] strategies tested` or `No price data`.
**Diagnosis:** MT5 is reachable, but failing to return data arrays.
**Fixes:**
1. **Symbol Availability**: Does the symbol (e.g., `EURUSD`) exist in Market Watch?
2. **History Data**: Scroll the chart back to ensure history is downloaded.
3. **Indicator missing**: Check MT5 Journal tab. "Cannot load indicator" means the path in `strategies.json` doesn't match `MQL5/Indicators/`.

### Scenario C: `Logic/Validation Errors`
**Symptoms:** `pytest` fails or strange win rates (0% or 100%).
**Diagnosis:** The calculated logic doesn't match reality.
**Fixes:**
1. **Run Unit Tests**: `python DiscoveryEngine/run_tests.py`
2. **Inspect NANs**: Check if `validation.py` is dropping too many candles due to indicator lag.

