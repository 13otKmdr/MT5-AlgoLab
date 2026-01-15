# Agent Instructions

> This file is mirrored across CLAUDE.md, AGENTS.md, and GEMINI.md so the same instructions load in any AI environment.

You operate within a 3-layer architecture that separates concerns to maximize reliability. LLMs are probabilistic, whereas most business logic is deterministic and requires consistency. This system fixes that mismatch.

## The 3-Layer Architecture

**Layer 1: Directive (What to do)**
- Basically just SOPs written in Markdown, live in `directives/`
- Define the goals, inputs, tools/scripts to use, outputs, and edge cases
- Natural language instructions, like you'd give a mid-level employee

**Layer 2: Orchestration (Decision making)**
- This is you. Your job: intelligent routing.
- Read directives, call execution tools in the right order, handle errors, ask for clarification, update directives with learnings
- You're the glue between intent and execution. E.g you don't try scraping websites yourself—you read `directives/scrape_website.md` and come up with inputs/outputs and then run `execution/scrape_single_site.py`

**Layer 3: Execution (Doing the work)**
- Deterministic Python scripts in `execution/`
- Environment variables, api tokens, etc are stored in `.env`
- Handle API calls, data processing, file operations, database interactions
- Reliable, testable, fast. Use scripts instead of manual work.

**Why this works:** if you do everything yourself, errors compound. 90% accuracy per step = 59% success over 5 steps. The solution is push complexity into deterministic code. That way you just focus on decision-making.

## Operating Principles

**1. Check for tools first**
Before writing a script, check `execution/` per your directive. Only create new scripts if none exist.

**2. Self-anneal when things break**
- Read error message and stack trace
- Fix the script and test it again (unless it uses paid tokens/credits/etc—in which case you check w user first)
- Update the directive with what you learned (API limits, timing, edge cases)
- Example: you hit an API rate limit → you then look into API → find a batch endpoint that would fix → rewrite script to accommodate → test → update directive.

**3. Update directives as you learn**
Directives are living documents. When you discover API constraints, better approaches, common errors, or timing expectations—update the directive. But don't create or overwrite directives without asking unless explicitly told to. Directives are your instruction set and must be preserved (and improved upon over time, not extemporaneously used and then discarded).

## Self-annealing loop

Errors are learning opportunities. When something breaks:
1. Fix it
2. Update the tool
3. Test tool, make sure it works
4. Update directive to include new flow
5. System is now stronger

## File Organization

**Deliverables vs Intermediates:**
- **Deliverables**: Google Sheets, Google Slides, or other cloud-based outputs that the user can access
- **Intermediates**: Temporary files needed during processing

**Directory structure:**
- `.tmp/` - All intermediate files (dossiers, scraped data, temp exports). Never commit, always regenerated.
- `execution/` - Python scripts (the deterministic tools)
- `directives/` - SOPs in Markdown (the instruction set)
- `skills/` - Specialized knowledge packages and workflows
- `.env` - Environment variables and API keys
- `credentials.json`, `token.json` - Google OAuth credentials (required files, in `.gitignore`)

**Key principle:** Local files are only for processing. Deliverables live in cloud services (Google Sheets, Slides, etc.) where the user can access them. Everything in `.tmp/` can be deleted and regenerated.

## Standard Troubleshooting Protocols

When tools fail, follow these checks before asking the user:

1.  **Connectivity**: If MT5/ZMQ fails, run `python DiscoveryEngine/health_check.py`.
2.  **Logic**: If unexpected results occur, run `python DiscoveryEngine/run_tests.py`.
3.  **Environment**: If imports fail, check `requirements.txt` and run `pip install`.

## Summary

You sit between human intent (directives) and deterministic execution (Python scripts). Read instructions, make decisions, call tools, handle errors, continuously improve the system.

Be pragmatic. Be reliable. Self-anneal.

---

## Project Status: Discovery Engine

**Status:** ✅ Python Core Fully Implemented
**Date:** 2026-01-14
**Last Updated:** 2026-01-14 19:40
**Directive:** [directives/discovery_engine_master_directive.md](directives/discovery_engine_master_directive.md)

### Overview
The Discovery Engine is a high-speed NNFX strategy discovery system that automates testing of thousands of Trigger + Confirmation indicator combinations. It uses Python as the "Brain" (orchestrator) and MT5 as the "Worker" (execution/data server), communicating via ZeroMQ.

### Architecture (3 Components)

1. **Python Orchestrator** ([DiscoveryEngine/](DiscoveryEngine/))
   - Generates all strategy combinations (Cartesian product)
   - Performs vectorized validation using NumPy/Pandas
   - Calculates performance metrics (Win Rate, Edge Score, Profit Factor, etc.)
   - Filters passing strategies and stores results in SQLite

2. **MT5 Worker** ([MT5/Experts/DiscoveryEngine/](MT5/Experts/DiscoveryEngine/))
   - ZeroMQ Server EA listens on tcp://*:5555
   - Loads indicators and retrieves buffer data
   - Provides OHLC price data
   - Executes commands: HEARTBEAT, LOAD_INDICATOR, GET_BUFFER, GET_PRICE_DATA, RESET_CHART

3. **ZeroMQ Bridge** (REQ/REP Pattern)
   - JSON-based protocol for command/response
   - Non-blocking communication with timeout handling
   - Automatic reconnection and error recovery

### File Structure

```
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
```

### Key Implementation Details

**1. Strategy Validation** ([logic/validation.py](DiscoveryEngine/logic/validation.py))
- Aligns buffers using Pandas with forward-fill for missing data
- Detects trigger signals (cross_zero, cross_threshold, direction modes)
- Validates with confirmation (same_direction, threshold modes)
- Calculates forward returns with lookforward candle window
- Returns win/loss statistics with pip calculations

**2. Performance Metrics** ([logic/statistics.py](DiscoveryEngine/logic/statistics.py))
- **Edge Score**: `(Win Rate × Avg Win) / (Loss Rate × Avg Loss)`
- **Profit Factor**: `Gross Profit / Gross Loss`
- **Sharpe Ratio**: Risk-adjusted returns
- **Max Drawdown**: Peak-to-trough decline in pips
- **Expectancy**: Expected value per trade

**3. ZeroMQ Protocol** ([bridge/zmq_client.py](DiscoveryEngine/bridge/zmq_client.py))
```json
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
```

**4. Configuration** ([config/strategies.json](DiscoveryEngine/config/strategies.json))
```json
{
  "mt5_host": "localhost",
  "mt5_port": 5555,
  "lookforward_candles": 10,
  "min_win_rate": 0.50,
  "min_edge_score": 1.0,
  "triggers": [...],
  "confirmations": [...]
}
```

### Usage

**Prerequisites:**
1. Install Python dependencies: `pip install -r requirements.txt`
2. Install mql-zmq library in MT5 (https://github.com/dingmaotu/mql-zmq)
3. Compile and attach ZeroMQ_Server.mq5 to any MT5 chart
4. Verify server logs show "ZeroMQ Server bound to tcp://*:5555"

**Run Discovery:**
```bash
cd DiscoveryEngine
python main.py
```

**Expected Output:**
- Progress logs: `[1/4] MACD + Stochastic`, `[2/4] MACD + ADX`, etc.
- Results saved to: `database/results.sqlite`
- Passing candidates exported to: `database/candidates.json`

### Data Flow

```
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
```

### Performance

- **Vectorized Processing**: NumPy operations on entire buffer arrays
- **No Backtesting**: Forward-looking validation only (faster)
- **Batch Operations**: All combinations tested in single connection
- **Typical Speed**: ~50-100 combinations/minute (depending on data size)

### Output Format

**SQLite Schema:**
```sql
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
```

**JSON Export:**
```json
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
```

### Next Steps

Passing candidates can be fed into the **Strategy Factory** for:
1. Deep backtesting with proper money management
2. Monte Carlo simulation for robustness testing
3. Walk-forward optimization
4. Live deployment preparation

### Documentation

- **User Guide**: [DiscoveryEngine/README.md](DiscoveryEngine/README.md)
- **Implementation Status**: [DiscoveryEngine/IMPLEMENTATION_STATUS.md](DiscoveryEngine/IMPLEMENTATION_STATUS.md)
- **Quick Start**: [DiscoveryEngine/QUICKSTART.md](DiscoveryEngine/QUICKSTART.md)
- **Architecture**: [directives/discovery_engine_master_directive.md](directives/discovery_engine_master_directive.md)
- **ZeroMQ Library**: https://github.com/dingmaotu/mql-zmq

### Recent Updates (2026-01-14)

**Python Core Implementation:**
- ✅ Created complete package structure following the master directive
- ✅ Implemented [bridge/zmq_client.py](DiscoveryEngine/bridge/zmq_client.py) - ZeroMQ client with REQ/REP pattern
- ✅ Implemented [logic/validation.py](DiscoveryEngine/logic/validation.py) - Vectorized NNFX strategy validation
- ✅ Implemented [logic/statistics.py](DiscoveryEngine/logic/statistics.py) - Performance metrics calculator
- ✅ Implemented [main.py](DiscoveryEngine/main.py) - Main orchestrator with SQLite integration
- ✅ Created [config/strategies.json](DiscoveryEngine/config/strategies.json) - Strategy configuration template
- ✅ Added [example_usage.py](DiscoveryEngine/example_usage.py) - Usage examples
- ✅ Documented in [IMPLEMENTATION_STATUS.md](DiscoveryEngine/IMPLEMENTATION_STATUS.md)

**Key Features:**
- Vectorized buffer operations using NumPy/Pandas for high performance
- Flexible signal detection (cross_zero, cross_threshold, direction modes)
- Comprehensive metrics: Edge Score, Profit Factor, Sharpe Ratio, Max Drawdown, Expectancy
- SQLite database for persistent storage + JSON export for downstream processing
- Context manager support for automatic connection cleanup
- Configurable filter thresholds for candidate selection
