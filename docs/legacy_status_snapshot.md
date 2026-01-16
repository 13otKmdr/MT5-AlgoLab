Project Status: Discovery Engine

Status: ✅ Python Core Fully Implemented
Date: 2026-01-14
Last Updated: 2026-01-14 19:40
Directive: directives/discovery_engine_master_directive.md

Overview

The Discovery Engine is a high-speed NNFX strategy discovery system that automates testing of thousands of Trigger + Confirmation indicator combinations. It uses Python as the "Brain" (orchestrator) and MT5 as the "Worker" (execution/data server), communicating via ZeroMQ.

Architecture (3 Components)

Python Orchestrator (DiscoveryEngine/)

Generates all strategy combinations (Cartesian product)

Performs vectorized validation using NumPy/Pandas

Calculates performance metrics (Win Rate, Edge Score, Profit Factor, etc.)

Filters passing strategies and stores results in SQLite

MT5 Worker (MT5/Experts/DiscoveryEngine/)

ZeroMQ Server EA listens on tcp://*:5555

Loads indicators and retrieves buffer data

Provides OHLC price data

Executes commands: HEARTBEAT, LOAD_INDICATOR, GET_BUFFER, GET_PRICE_DATA, RESET_CHART

ZeroMQ Bridge (REQ/REP Pattern)

JSON-based protocol for command/response

Non-blocking communication with timeout handling

Automatic reconnection and error recovery

File Structure

DiscoveryEngine/
├── main.py                          # Entry point & DiscoveryEngine class
├── requirements.txt                 # pyzmq, numpy, pandas
├── config/
│   └── strategies.json             # Indicator catalog & filter params
├── bridge/
│   └── zmq_client.py               # ZMQClient class (MT5 communication)
├── logic/
│   ├── validation.py               # StrategyValidator (NNFX rules)
│   └── statistics.py               # PerformanceCalculator (metrics)
└── database/
    └── results.sqlite              # SQLite storage (auto-created)

MT5/
└── Experts/DiscoveryEngine/
    └── ZeroMQ_Server.mq5           # ZeroMQ server EA


Key Implementation Details

1. Strategy Validation (logic/validation.py)

Aligns buffers using Pandas with forward-fill for missing data

Detects trigger signals (cross_zero, cross_threshold, direction modes)

Validates with confirmation (same_direction, threshold modes)

Calculates forward returns with lookforward candle window

Returns win/loss statistics with pip calculations

2. Performance Metrics (logic/statistics.py)

Edge Score: (Win Rate × Avg Win) / (Loss Rate × Avg Loss)

Profit Factor: Gross Profit / Gross Loss

Sharpe Ratio: Risk-adjusted returns

Max Drawdown: Peak-to-trough decline in pips

Expectancy: Expected value per trade

3. ZeroMQ Protocol (bridge/zmq_client.py)

// Request
{
  "action": "GET_BUFFER",
  "payload": {
    "indicator_name": "NNFX-Strategy\\Triggers\\MACD",
    "parameters": [12, 26, 9],
    "buffer_index": 0,
    "count": 1000
  }
}

// Response
{
  "status": "OK",
  "data": [0.0012, 0.0015, 0.0011, ...]
}


4. Configuration (config/strategies.json)

{
  "mt5_host": "localhost",
  "mt5_port": 5555,
  "lookforward_candles": 10,
  "min_win_rate": 0.50,
  "min_edge_score": 1.0,
  "triggers": [...],
  "confirmations": [...]
}


Usage

Prerequisites:

Install Python dependencies: pip install -r requirements.txt

Install mql-zmq library in MT5 (https://github.com/dingmaotu/mql-zmq)

Compile and attach ZeroMQ_Server.mq5 to any MT5 chart

Verify server logs show "ZeroMQ Server bound to tcp://*:5555"

Run Discovery:

cd DiscoveryEngine
python main.py


Expected Output:

Progress logs: [1/4] MACD + Stochastic, [2/4] MACD + ADX, etc.

Results saved to: database/results.sqlite

Passing candidates exported to: database/candidates.json

Data Flow

1. Load config (strategies.json)
2. Connect to MT5 via ZeroMQ
3. For each Trigger × Confirmation combination:
   a. Get trigger buffer from MT5
   b. Get confirmation buffer from MT5
   c. Get price buffer (OHLC) from MT5
   d. Align buffers (Pandas)
   e. Detect signals (NumPy vectorization)
   f. Calculate forward returns
   g. Compute performance metrics
   h. Filter by Win Rate & Edge Score
   i. Save to database if passes
4. Export candidates to JSON
5. Disconnect from MT5


Performance

Vectorized Processing: NumPy operations on entire buffer arrays

No Backtesting: Forward-looking validation only (faster)

Batch Operations: All combinations tested in single connection

Typical Speed: ~50-100 combinations/minute (depending on data size)

Output Format

SQLite Schema:

CREATE TABLE strategies (
  id INTEGER PRIMARY KEY,
  trigger_name TEXT,
  trigger_params TEXT,
  confirmation_name TEXT,
  confirmation_params TEXT,
  total_trades INTEGER,
  wins INTEGER,
  losses INTEGER,
  win_rate REAL,
  edge_score REAL,
  profit_factor REAL,
  sharpe_ratio REAL,
  expectancy_pips REAL,
  max_drawdown_pips REAL,
  ...
)


JSON Export:

[
  {
    "trigger_name": "NNFX-Strategy\\Triggers\\MACD",
    "trigger_params": "[12, 26, 9]",
    "confirmation_name": "NNFX-Strategy\\Confirmations\\Stochastic",
    "confirmation_params": "[5, 3, 3]",
    "win_rate": 0.62,
    "edge_score": 1.45,
    "total_trades": 48,
    ...
  }
]


Next Steps

Passing candidates can be fed into the Strategy Factory for:

Deep backtesting with proper money management

Monte Carlo simulation for robustness testing

Walk-forward optimization

Live deployment preparation

Documentation

User Guide: DiscoveryEngine/README.md

Implementation Status: DiscoveryEngine/IMPLEMENTATION_STATUS.md

Quick Start: DiscoveryEngine/QUICKSTART.md

Architecture: directives/discovery_engine_master_directive.md

ZeroMQ Library: https://github.com/dingmaotu/mql-zmq

Recent Updates (2026-01-14)

Python Core Implementation:

✅ Created complete package structure following the master directive

✅ Implemented bridge/zmq_client.py - ZeroMQ client with REQ/REP pattern

✅ Implemented logic/validation.py - Vectorized NNFX strategy validation

✅ Implemented logic/statistics.py - Performance metrics calculator

✅ Implemented main.py - Main orchestrator with SQLite integration

✅ Created config/strategies.json - Strategy configuration template

✅ Added example_usage.py - Usage examples

✅ Documented in IMPLEMENTATION_STATUS.md

Key Features:

Vectorized buffer operations using NumPy/Pandas for high performance

Flexible signal detection (cross_zero, cross_threshold, direction modes)

Comprehensive metrics: Edge Score, Profit Factor, Sharpe Ratio, Max Drawdown, Expectancy

SQLite database for persistent storage + JSON export for downstream processing

Context manager support for automatic connection cleanup

Configurable filter thresholds for candidate selection
