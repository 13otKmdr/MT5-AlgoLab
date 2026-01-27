---
name: python-core
description: Build the Python Logic Core of the Discovery Engine (MT5 Bridge & Stacking Logic)
---

# Python Core Skill

Use this skill when building or maintaining the Python Logic Core of the Discovery Engine. This component connects to MT5 using the native `MetaTrader5` package, requests data, and runs the "Stacking" validation logic.

## Context

MT5 is just a data server. Python is the brain. You are building the Orchestrator.

## 1. Project Structure

```text
DiscoveryEngine/
├── core/
│   ├── mt5_client.py   # MT5 Client Bridge
│   └── logic.py        # Vectorized Validation
├── main.py             # Entry point
└── requirements.txt    # MetaTrader5, pandas, numpy
```

## 2. MT5 Client (`mt5_client.py`)

**Library**: Use `MetaTrader5` official package

**Methods**:
- `connect()`: Initialize via `mt5.initialize()`
- `get_buffer(handle, buffer_idx, count)`: Returns Numpy Array
- `heartbeat()`: Returns True if connected to terminal

## 3. Logic Layer (`logic.py`) - The "Stacker"

**Input**: Two Numpy Arrays (`trigger_buffer`, `confirm_buffer`, `price_data`)

**Logic** (Vectorized - no for-loops!):

```python
# Pseudo-code for speed
trigger_signal = (buffer_a > threshold)
confirm_signal = (buffer_b > 0)
valid_entry = trigger_signal & confirm_signal
```

**Metric**: Calculate "Forward Return" (Change in Price N bars after Signal)

**Output**: Dictionary `{'win_rate': 0.55, 'trade_count': 120, 'edge_score': 1.2}`

## 4. Deliverables

- Working Python script: Connect -> Request Data -> Calculate Score -> Print Result
- Unit Test using mock data (don't rely on MT5 for the unit test)

## Constraints

- **Speed**: This verification loop is the bottleneck. Must process arrays instantly
- **Type Safety**: Use Python Type Hints
