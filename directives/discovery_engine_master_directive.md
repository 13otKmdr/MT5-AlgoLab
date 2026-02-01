---
title: Directive: Discovery Engine (Python + MetaTrader5 Package)
description: Master directive for building a high-speed Discovery Engine using Python and MT5.
type: master-directive
---

# Directive: Discovery Engine (Python + MetaTrader5 Package)

## Goal Description
Build a high-speed **Discovery Engine** that uses Python as the "Brain" and MT5 as the "Data Server". The system will automate the testing of thousands of Trigger + Confirmation combinations using the official **MetaTrader5 Python package** to fetch indicator data and price history, then calculate performance metrics in Python.

**Note:** We use the official `MetaTrader5` Python package (pip install MetaTrader5).

## Architecture Guidelines
- **Python (Orchestrator)**: Holds the "Master List" of strategies/indicators. Decisions (filtering, ranking) happen here.
- **MT5 (Data Server)**: Provides price data and built-in indicator buffers via the MetaTrader5 Python API.
- **MetaTrader5 Package (Bridge)**: Official Python API for direct MT5 terminal communication.

## Component 1: The MetaTrader5 Python Bridge
**Role**: Connect to MT5 terminal and fetch data using the official Python API.

### 1.1 `mt5_client.py` (Python Module)
- **Dependencies**: `MetaTrader5` package (pip install MetaTrader5).
- **Functions**:
    - `connect()`: Initialize connection to MT5 terminal.
    - `get_price_data()`: Fetch OHLCV data using `copy_rates_from_pos()`.
    - `get_indicator_handle()`: Create indicator handles using `iRSI()`, `iMACD()`, etc.
    - `get_indicator_buffer()`: Fetch indicator data using `copy_buffer()`.
    - `disconnect()`: Clean shutdown.

### 1.2 Built-in Indicators Supported
- RSI, MACD, Stochastic, ADX, ATR, Bollinger Bands, CCI, MA, etc.
- All standard MT5 indicators accessible via `iIndicatorName()` functions.


## Component 2: The Python Orchestrator (Client)
**Role**: Organize the tests, calculate logic, filter results.

### 2.1 Project Structure
```text
DiscoveryEngine/
├── main.py                 # Entry point
├── config/
│   └── strategies.json     # Definitions of tests to run
├── bridge/
│   └── mt5_client.py       # MetaTrader5 Python API wrapper
├── logic/
│   ├── validation.py       # NNFX Rules (Trigger matches Confirmation?)
│   └── statistics.py       # Win Rate, Edge Score calc
└── database/
    └── results.sqlite      # Store passing strategies
```

### 2.2 The "Stacking" Logic (validation.py)
Instead of backtesting, we use **Vectorized Buffer Analysis (Pandas/Numpy)**.
1.  **Fetch Data**: Get Buffer A (Trigger) and Buffer B (Confirmation) and Buffer C (Close Price).
2.  **Align**: Ensure arrays are same length/timeframe.
3.  **Vector Operation**:
    ```python
    # Pseudo-code for speed
    trigger_signal = (buffer_a > threshold)
    confirm_signal = (buffer_b > 0)
    valid_entry = trigger_signal & confirm_signal
    ```
4.  **Forward Test**: Look ahead `N` candles from `valid_entry` indices to calculate Win/Loss.

## Component 3: Data Handoff (Pipelines)
### 3.1 Input Feed (Upstream)
- **Format**: JSON catalog of MQL5 indicators with their parameter signatures.
- **Source**: "Scraped Internet" repo or "Converted PineScript" repo.

### 3.2 Output Feed (Downstream)
- **Format**: `candidates.json`
- **Content**: List of Strategy Objects that passed the filter (>50% Win Rate, >1.0 Edge Score).
- **Destination**: The **Strategy Factory** (for deep backtesting with money management).

## Component 4: Parallel Execution (Best Practice)

> [!IMPORTANT]
> **Always run Discovery in parallel by timeframe** for 3x speedup.

### 4.1 Parallel Configuration
Maintain separate config files per timeframe and stage:
- `config/trigger_analyzer_H1.json` → stage-specific configs
- `config/confirmation_analyzer_H1.json` → outputs to `nnfx_candidates_H1.json`
- (Similar pattern for H4, D1 timeframes)

### 4.2 Execution Commands
```bash
# UNIFIED DISCOVERY ENTRY POINT - Use run_discovery.py
# Run simultaneously in 3 terminals for parallel execution:
python execution/run_discovery.py --category crypto --timeframe H1
python execution/run_discovery.py --category crypto --timeframe H4
python execution/run_discovery.py --category crypto --timeframe D1

# Alternative: Run all timeframes sequentially for a category
python execution/run_discovery.py --category crypto
```

### 4.3 Merge Results
After completion, merge databases:
```powershell
python execution/merge_candidates.py
```

### 4.4 Why Parallel?
- MT5 Python binding is single-connection per process.
- Each timeframe produces independent results.
- No file conflicts (separate output JSONs).
- ~3x wall-clock speedup.
