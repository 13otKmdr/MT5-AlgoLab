# Agent Directive: Python Discovery Core Developer

## Goal
Build the **Python Logic Core** of the Discovery Engine. This component connects to MT5, requests data, and runs the "Stacking" validation logic.

## Context
MT5 is just a data server. Python is the brain. You are building the Orchestrator.

## Requirements

### 1. Project Structure
Create this structure in `C:\Users\jaredking\dev.win\AlgoLab\MT5-AlgoLab\DiscoveryEngine`:
```text
DiscoveryEngine/
├── core/
│   ├── bridge.py       # ZMQ Client
│   └── logic.py        # Vectorized Validation
├── main.py             # Entry point
└── requirements.txt    # pyzmq, pandas, numpy
```

### 2. Develop `bridge.py`
*   **Lib**: Use `pyzmq`.
*   **Socket**: `REQ` pattern (connect to localhost:5555).
*   **Methods**:
    *   `get_buffer(indicator_path, params, buffer_idx, count)`: Returns Numpy Array.
    *   `ping()`: Returns True if server alive.

### 3. Develop `logic.py` (The "Stacker")
*   **Input**: Two Numpy Arrays (`trigger_buffer`, `confirm_buffer`, `price_data`).
*   **Logic**:
    *   **Vectorized**: Use `numpy` or `pandas` (no for-loops!).
    *   **Rule**: `Signal = (Trigger > X) & (Confirm > Y)`.
    *   **Metric**: Calculate "Forward Return" (Change in Price N bars after Signal).
*   **Output**: Dictionary `{'win_rate': 0.55, 'trade_count': 120, 'edge_score': 1.2}`.

### 4. Deliverables
*   Working Python script that can Connect -> Request Data -> Calculate Score -> Print Result.
*   Unit Test using mock data (don't rely on MT5 for the unit test).

## Constraints
*   **Speed**: This verification loop is the bottleneck. It must process arrays instantly.
*   **Type Safety**: Use Python Type Hints.
