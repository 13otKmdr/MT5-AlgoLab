# Directive: Discovery Engine (Python + ZeroMQ)

## Goal Description
Build a high-speed **Discovery Engine** that uses Python as the "Brain" and MT5 as the "Execution/Data Server". The system will automate the testing of thousands of Trigger + Confirmation + Trendline combinations by sending commands to MT5 via ZeroMQ, receiving buffer data, and calculating performance metrics in Python.

**Note:** ZeroMQ is a free, open-source high-performance messaging library.

## Architecture Guidelines
- **Python (Orchestrator)**: Holds the "Master List" of strategies/indicators. Decisions (filtering, ranking) happen here.
- **MT5 (Worker)**: Dumb execution node. Loads indicators, grabs buffers, sends data. No trading logic.
- **ZeroMQ (Bridge)**: The nervous system transporting JSON commands and Arrays.

## Component 1: The MQL5 Bridge (Server)
**Role**: Listen for commands, execute MQL5 functions, return result.

### 1.1 `ZeroMQ_Server.mq5` (EA)
- **Dependencies**: `mql4zmq.dll` (or similar Wrapper).
- **Loop**: `OnTimer()` or `OnTick()` checks ZMQ socket for messages.
- **Command Router**:
    - `HEARTBEAT`: Returns "ALIVE".
    - `LOAD_INDICATOR`: Calls `iCustom()`, returns Handle.
    - `GET_BUFFER`: Calls `CopyBuffer()`, returns JSON Array of doubles.
    - `RESET_CHART`: Clears chart objects/indicators.

### 1.2 JSON Protocol (Example)
**Request (Python -> MT5)**
```json
{
  "action": "GET_BUFFER",
  "payload": {
    "indicator_name": "NNFX-Strategy\\Trend\\SuperTrend",
    "parameters": [10, 3.0],
    "buffer_index": 0,
    "count": 1000
  }
}
```

**Response (MT5 -> Python)**
```json
{
  "status": "OK",
  "data": [1.1234, 1.1235, 1.1238, ...]
}
```

## Component 2: The Python Orchestrator (Client)
**Role**: Organize the tests, calculate logic, filter results.

### 2.1 Project Structure
```text
DiscoveryEngine/
├── main.py                 # Entry point
├── config/
│   └── strategies.json     # Definitions of tests to run
├── bridge/
│   └── zmq_client.py       # Handles REQ/REP socket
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
