---
name: discovery-engine
description: Orchestrate the NNFX Discovery Engine to find strategy candidates using the MetaTrader5 Python package
---

# Discovery Engine Skill

This skill allows you to operate the Python-based Discovery Engine, which uses vectorization and the official **MetaTrader5** Python package to test thousands of Trigger+Confirmation combinations against MT5 price data and built-in indicators.

## Prerequisites
- MT5 Terminal running (no EA required for built-in indicators).
- Python environment with `MetaTrader5`, `numpy`, `pandas` installed.

## 1. System Validation (CRITICAL FIRST STEP)
Before running any discovery campaigns, you MUST validate the system integrity.

```bash
# 1. Check MT5 Connectivity & Data Flow
python DiscoveryEngine/health_check.py --mode all

# 2. Verify Logic Correctness
python DiscoveryEngine/run_tests.py
```
**IF VALIDATION FAILS:** Stop. Do not proceed to discovery. Diagnose the issue (MT5 closed? Code broken?).

## 2. Configuration (`config/strategies.json`)
Modify this file to define your search space.
- `triggers`: List of entry indicators to test (use built-in indicator names like "RSI", "MACD").
- `confirmations`: List of filter indicators.
- `min_win_rate` / `min_edge_score`: Filtering thresholds.

## 3. Execution
Run the engine to process the Cartesian product of configured strategies.

```bash
python DiscoveryEngine/main.py
```

## 4. Output
- **Database**: Results saved to `DiscoveryEngine/database/results.sqlite`.
- **Candidates**: Passing strategies exported to `DiscoveryEngine/database/candidates.json`.

## 5. Troubleshooting
- **MT5 Connection Failed**: Ensure MT5 terminal is running and accessible.
- **Empty Results**: Check `health_check.py --mode data` to ensure price history is available.
- **Indicator Errors**: Verify indicator names match MT5 built-in indicators (RSI, MACD, etc.).
