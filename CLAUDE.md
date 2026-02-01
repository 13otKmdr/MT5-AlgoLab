# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## MT5-AlgoLab: NNFX Strategy Discovery System

Automated trading strategy discovery and backtesting system for NNFX (No Nonsense Forex) strategies using MetaTrader 5.

**Requirements:** Python 3.9+, MetaTrader 5 Terminal, dependencies: `pip install -r requirements.txt`

**Critical Requirement:** MT5 terminal must be running for all discovery/backtesting operations.

> **RSI EXCLUSION WARNING:** Do NOT use RSI as a Trigger or Exit indicator. It generates zero-trade strategies in the current implementation. See [directives/DO_NOT_USE_RSI.md](directives/DO_NOT_USE_RSI.md) for details.

### System Architecture

```
DiscoveryEngine/           → 4-Stage SIGNAL discovery (no trade simulation)
├── bridge/mt5_client.py   → MT5 terminal communication
├── bridge/symbol_normalizer.py → Multi-broker symbol mapping
├── logic/nnfx_validation.py → NNFX rules & robustness validation
├── main_trigger_analyzer.py    → Stage 1: Trigger discovery
├── main_confirmation_analyzer.py → Stage 2: Confirmation discovery
├── main_baseline_analyzer.py   → Stage 3: Baseline discovery
├── main_volume_analyzer.py     → Stage 4: Volume discovery
└── config/*.json          → Discovery configurations & broker symbol mapping

StrategyFactory/           → TRADE simulation + Exit optimization
├── backtesting/engine.py  → Full position engine with 2-stage exit
├── strategies/            → Strategy implementations
├── utils/param_generator.py → Exit parameter optimization
└── risk/exposure_manager.py → Currency exposure limits

execution/                 → Orchestration scripts (see INDEX.md)
├── run_discovery.py       → **UNIFIED DISCOVERY ENTRY POINT** (USE THIS!)
├── indicators_library.py  → 42 Python-native indicators
└── report_discovery_metrics.py → Metrics extraction

output/                    → Generated reports and portfolios
production_builds/         → Deployment-ready builds (FTMO, MT5-Portfolio, etc.)
live/                      → Live trading components
```

### Discovery vs Strategy Factory

| Component | Purpose | What It Does |
|-----------|---------|--------------|
| **DiscoveryEngine** | Signal discovery | Tests indicator combinations for valid SIGNALS only (no trades) |
| **StrategyFactory** | Trade simulation | Simulates actual trades with exit indicator optimization |

**Discovery Engine (4 Stages):**
1. **Trigger** - Find momentum indicators that generate entry signals
2. **Confirmation** - Find confirmation indicators that align with trigger
3. **Baseline** - Find trend filters (moving averages)
4. **Volume** - Find volume/volatility filters

**Strategy Factory (Trade Simulation):**
- Entry: 2% position size, SL at 1.5x ATR
- Exit (2-stage):
  - **TP1 Hit**: 50% closed at 1.5x ATR, SL moves to breakeven
  - **Runner (remaining 50%)**: ATR-based trailing stop (default) or exit indicator
- Trailing stop: Tracks highest high (longs) / lowest low (shorts), trails at N×ATR
- IS/OS validation + Monte Carlo stress testing

---

## ⚠️ CRITICAL: Discovery Workflow

### ALWAYS USE `run_discovery.py`

There is **ONE and ONLY ONE** script for running discovery workflows:

```bash
python execution/run_discovery.py --category <CATEGORY> [--timeframe <TF>] [--run-backtest]
```

### Discovery Examples

```bash
# Full discovery for crypto (all timeframes: H1, H4, D1)
python execution/run_discovery.py --category crypto

# Specific timeframe only
python execution/run_discovery.py --category crypto --timeframe H1

# With Strategy Factory backtest validation
python execution/run_discovery.py --category crypto --run-backtest

# Single symbol (advanced)
python execution/run_discovery.py --symbol EURUSD --timeframe H4
```

### Available Categories

| Category | Symbols (Canonical) |
|----------|---------------------|
| `crypto` | BTCUSD |
| `commodities` | XAUUSD, XAGUSD, USOIL |
| `indices` | US500, US100, US30 |
| `spot_fx_tier1` | EURUSD, AUDUSD, USDCAD, + 13 more |
| `spot_fx_tier2` | GBPAUD, GBPCAD, GBPJPY, + 9 more |
| `spot_fx_tier3` | EURNOK, USDZAR, USDNOK |
| `spot_fx_tier4` | USDMXN |

> **Note:** The system uses canonical symbol names internally (e.g., `EURUSD`, `BTCUSD`) and automatically translates to broker-specific names (e.g., `EURUSD.sim`, `BTCF26`) at runtime. See [Symbol Normalization](#-symbol-normalization-multi-broker-support) below.

### Output

The script automatically prints a **metrics summary** at the end including:
- Total candidates, win rate, profit factor, trade count
- Per-symbol breakdown
- Backtest results (if `--run-backtest` used)

**Output files:**
- Discovery: `DiscoveryEngine/database/volume_analysis_{category}_{timeframe}.json`
- Candidates: `StrategyFactory/candidates/discovery_candidates_{category}_{timeframe}.json`
- Backtest: `StrategyFactory/reports/backtest_results_{category}_{timeframe}.json`

---

### Common Commands

| Task | Command |
|------|---------|
| **Health check** | `python DiscoveryEngine/health_check.py` |
| **Discovery (any category)** | `python execution/run_discovery.py --category crypto` |
| **Discovery + Backtest** | `python execution/run_discovery.py --category crypto --run-backtest` |
| **Report metrics** | `python execution/report_discovery_metrics.py --category crypto --timeframe H1` |
| **Portfolio backtest** | `python execution/run_optimized_portfolio.py` |
| **View results** | `python execution/show_discovery_results.py --days 7` |

### Strategy Factory Backtest

Run backtests on discovery candidates with trailing stop or exit indicator:

```bash
# Default: ATR-based trailing stop (1.0x ATR)
python StrategyFactory/run_batch_backtest.py --timeframe H4 \
  --candidates StrategyFactory/candidates/discovery_candidates_spot_fx_tier1_H4.json

# Custom trailing multiplier (tighter: 0.75x ATR)
python StrategyFactory/run_batch_backtest.py --timeframe H4 --trail-mult 0.75 \
  --candidates StrategyFactory/candidates/discovery_candidates_spot_fx_tier1_H4.json

# Wider trailing (1.5x ATR)
python StrategyFactory/run_batch_backtest.py --timeframe H4 --trail-mult 1.5 \
  --candidates StrategyFactory/candidates/discovery_candidates_spot_fx_tier1_H4.json

# Disable trailing stop (use exit indicator instead)
python StrategyFactory/run_batch_backtest.py --timeframe H4 --no-trailing \
  --candidates StrategyFactory/candidates/discovery_candidates_spot_fx_tier1_H4.json
```

**Trailing Stop Parameters:**
| Flag | Default | Description |
|------|---------|-------------|
| `--trail-mult` | 1.0 | ATR multiplier for trailing distance |
| `--no-trailing` | false | Disable trailing, use exit indicator |

### Python Indicators Library

`execution/indicators_library.py` provides 42 native Python indicators for fast discovery without MT5 context switching. Categories:
- Trend: ALMA, JMA, TEMA, DEMA, KAMA, Hull MA, ZLEMA
- Momentum: RSI, CCI, TRIX, ROC, Williams %R, Stochastic
- Volatility: ATR, Keltner, Donchian, Bollinger
- Volume: OBV, MFI, AD, Force Index

---

## 🔧 Symbol Normalization (Multi-Broker Support)

The system includes a comprehensive symbol normalization layer that enables seamless operation across multiple brokers with different naming conventions.

### How It Works

**Canonical Symbols** (used internally):
- Forex: `EURUSD`, `GBPUSD`, `USDJPY` (6 chars, base+quote)
- Commodities: `XAUUSD`, `XAGUSD`, `USOIL` (descriptive names)
- Indices: `US500`, `US100`, `US30` (standard names)
- Crypto: `BTCUSD`, `ETHUSD` (base+USD)

**Broker Variants** (automatically translated):
- FTMO: `EURUSD.sim`, `BTCF26`, `XAUG26`
- FXPro: `EURUSDm` (micro lots)
- OANDA: `EUR_USD` (underscore separator)
- IC Markets: `EURUSD` (standard naming)
- Futures: `BTCF26`, `XAUG26` (contract codes)

### Usage

**Basic Conversion:**
```python
from DiscoveryEngine.bridge.symbol_normalizer import SymbolNormalizer

normalizer = SymbolNormalizer()

# Convert broker-specific to canonical
canonical = normalizer.to_canonical('EURUSD.sim')  # Returns: 'EURUSD'
canonical = normalizer.to_canonical('BTCF26')      # Returns: 'BTCUSD'

# Convert canonical to broker-specific
ftmo_sym = normalizer.to_broker('EURUSD', broker_id='ftmo')     # Returns: 'EURUSD.sim'
futures_sym = normalizer.to_broker('BTCUSD', broker_id='futures')  # Returns: 'BTCF26'
```

**Environment-Aware Usage:**
```python
from execution.symbol_config import get_symbol, get_canonical_symbol

# Get symbol for current environment (local vs FTMO VPS)
symbol = get_symbol("EURUSD")  # Local: "EURUSD", FTMO VPS: "EURUSD.sim"

# Convert broker-specific to canonical
canonical = get_canonical_symbol("EURUSD.sim")  # Returns: "EURUSD"
```

### Configuration

Add new brokers or symbols by editing `DiscoveryEngine/config/broker_symbol_mapping.json`:

```json
{
  "broker_variants": {
    "new_broker": {
      "name": "New Broker Name",
      "suffix": ".suffix",
      "variant_mappings": {
        "EURUSD.suffix": "EURUSD",
        "GBPUSD.suffix": "GBPUSD"
      }
    }
  }
}
```

### Discovery Pipeline Integration

The discovery pipeline automatically handles symbol normalization:

1. **Input**: Canonical symbols in config (e.g., `EURUSD`)
2. **Translation**: `MT5Client.resolve_symbol()` converts to broker-specific
3. **MT5 Query**: Broker-specific symbol used for data fetch
4. **Output**: Results stored with canonical symbol names

```bash
# Discovery uses canonical symbols
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H4

# Output files use canonical symbols (not EURUSD.sim)
# DiscoveryEngine/database/volume_analysis_spot_fx_tier1_H4.json
```

### Supported Brokers

| Broker ID | Name | Pattern | Example |
|-----------|------|---------|---------|
| `ftmo` | FTMO Proprietary Trading | `.sim` suffix | `EURUSD.sim` |
| `icmarkets` | IC Markets | No suffix | `EURUSD` |
| `pepperstone` | Pepperstone | No suffix | `EURUSD` |
| `fxpro` | FXPro | `m` suffix | `EURUSDm` |
| `oanda` | OANDA | Underscore | `EUR_USD` |
| `futures` | CME/CBOT Futures | Contract codes | `BTCF26`, `XAUG26` |

### Testing Symbol Normalization

```bash
# Test the normalizer
python DiscoveryEngine/bridge/symbol_normalizer.py

# Run unit tests
pytest tests/test_symbol_normalizer.py -v
```

### Documentation

See `docs/symbol_normalization.md` for complete documentation including:
- Adding new brokers
- Troubleshooting symbol issues
- Pre-deployment checklists
- Best practices

---

## Operating Model: DOE Architecture

The codebase uses a 3-layer separation of concerns:

### D — Directives (`directives/*.md`)
Standard Operating Procedures defining goals, inputs, and outputs. Check these before executing complex workflows.

### O — Orchestration (You)
Route decisions and coordinate execution. Do NOT perform calculations yourself—delegate to Python scripts.

**Workflow:** Read directive → Plan → Build/update script → Execute → Verify → Self-correct if needed

### E — Execution (`execution/*.py`)
Deterministic Python scripts for all heavy lifting. Check `execution/INDEX.md` before creating new scripts.

**Key Rules:**
- Never hardcode values—use CLI args or config files
- Use `verb_noun.py` naming: `run_discovery.py`, `merge_candidates.py`
- Add new scripts to `execution/INDEX.md`
- Intermediate files → `.tmp/` (ephemeral)
- Final outputs → `output/` or cloud

### Code First Mandate

If asked to calculate, count, or analyze data—write a script, don't compute in your head:
- ❌ "I counted 452 trades"
- ✅ "Running `execution/count_trades.py` to get exact count"

### Self-Annealing Loops

Errors are learning opportunities. You are expected to fix your own breaks:

1. Execute Script → Error
2. Read Traceback → Diagnose
3. Patch Script → Retry (unless it uses paid tokens/credits—check with user first)
4. **Update Learnings**: Once fixed, if the error was due to structural fragility or non-obvious logic, **you MUST update `directives/system_architecture_learnings.md`** with the issue, cause, and resolution.
5. System is now stronger.

---

## Key Files Reference

| Path | Purpose |
|------|---------|
| `execution/INDEX.md` | Script catalog—check before creating new scripts |
| `skills/SKILLS_INDEX.md` | Specialized task modules |
| `directives/discovery_engine_master_directive.md` | Discovery workflow SOP |
| `directives/system_validation_master.md` | Validation SOP |
| `directives/DO_NOT_USE_RSI.md` | Critical RSI exclusion warning |
| `directives/production_build_requirements.md` | Production build checklist & broker symbol resolution |
| `docs/symbol_normalization.md` | Multi-broker symbol normalization documentation |
| `DiscoveryEngine/config/broker_symbol_mapping.json` | Broker-to-canonical symbol mappings |
| `DiscoveryEngine/config/28pair_discovery.json` | All 28 major forex pairs config |
| `DiscoveryEngine/bridge/symbol_normalizer.py` | Symbol normalization engine |
| `execution/symbol_config.py` | Environment-aware symbol utilities |
| `production_builds/` | Deployment-ready builds for specific environments |
