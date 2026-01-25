# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## MT5-AlgoLab: NNFX Strategy Discovery System

Automated trading strategy discovery and backtesting system for NNFX (No Nonsense Forex) strategies using MetaTrader 5.

**Critical Requirements:**
- Windows OS (required for MetaTrader 5)
- MT5 terminal must be running for all discovery/backtesting operations
- Python 3.9+ with `MetaTrader5` package

> **RSI EXCLUSION:** Do NOT use RSI as a Trigger or Exit indicator. It generates zero-trade strategies in the current implementation. See `directives/DO_NOT_USE_RSI.md`.

### System Architecture

```
DiscoveryEngine/           → Strategy discovery (Python + MT5 API)
├── bridge/mt5_client.py   → MT5 terminal communication
├── logic/nnfx_validation.py → NNFX rules & robustness validation
├── main_*.py              → Stage-specific analyzers (trigger, confirmation, etc.)
└── config/*.json          → Discovery configurations

StrategyFactory/           → Deep backtesting with money management
├── backtesting/engine.py  → Full position engine & metrics
├── strategies/            → Strategy implementations (e.g., trix_aroon_ema.py)
└── risk/exposure_manager.py → Currency exposure limits

execution/                 → Orchestration scripts (see INDEX.md)
├── indicators_library.py  → 42 Python-native indicators
├── run_5stage_discovery.py → 5-stage NNFX pipeline
└── run_pipeline.py        → Full automation

output/                    → Generated reports and portfolios
```

### NNFX 5-Stage Discovery Pipeline

The primary discovery workflow follows NNFX methodology:

```bash
# Run complete 5-stage pipeline for a timeframe
python execution/run_5stage_discovery.py --timeframe H1

# Stages run sequentially:
# 1. Trigger    → Find entry signals (main_trigger_analyzer.py)
# 2. Confirmation → Filter false signals (main_confirmation_analyzer.py)
# 3. Baseline   → Trend alignment (main_baseline_analyzer.py)
# 4. Volume     → Volatility confirmation (main_volume_analyzer.py)
# 5. Exit       → Dynamic SL/TP (main_exit_analyzer.py)
```

Each stage builds on previous results via progressive filtering.

### Common Commands

| Task | Command |
|------|---------|
| **Health check** | `python DiscoveryEngine/health_check.py` |
| **5-stage discovery** | `python execution/run_5stage_discovery.py --timeframe H1` |
| **Single pair discovery** | `python DiscoveryEngine/run.py --symbol EURUSD --timeframe H1` |
| **FTMO category discovery** | `python execution/run_ftmo_category_discovery.py --category crypto` |
| **Portfolio backtest** | `python execution/run_optimized_portfolio.py` |
| **View results** | `python execution/show_discovery_results.py --days 7` |

### Testing

Two test suites exist (both run in CI):

```bash
# DiscoveryEngine unit tests (validation, statistics, NNFX rules)
python DiscoveryEngine/run_tests.py

# Live system tests (compliance, lot sizing)
pytest tests/
```

Test files are located in:
- `DiscoveryEngine/logic/test_*.py` - Core logic tests
- `tests/test_*.py` - Integration/system tests

### Parallel Execution (Multi-Timeframe)

Run discovery in parallel terminals for each timeframe, then merge:

```powershell
# Terminal 1: python execution/run_5stage_discovery.py --timeframe H1
# Terminal 2: python execution/run_5stage_discovery.py --timeframe H4
# Terminal 3: python execution/run_5stage_discovery.py --timeframe D1
# After: python execution/merge_candidates.py
```

### Configuration System

Configs are parameterized by timeframe and stage:
- `DiscoveryEngine/config/trigger_analyzer_H1.json`
- `DiscoveryEngine/config/confirmation_analyzer_H1.json`
- Output: `database/nnfx_candidates_H1.json`

**Symbol Suffixes:** Use `execution/symbol_config.py` for environment-based symbol handling (e.g., `.sim` suffix for simulation brokers).

### Python Indicators Library

`execution/indicators_library.py` provides 42 native Python indicators for fast discovery without MT5 context switching. Categories:
- Trend: ALMA, JMA, TEMA, DEMA, KAMA, Hull MA, ZLEMA
- Momentum: RSI, CCI, TRIX, ROC, Williams %R, Stochastic
- Volatility: ATR, Keltner, Donchian, Bollinger
- Volume: OBV, MFI, AD, Force Index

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

### Self-Annealing

When scripts fail: Read error → Fix → Retry → Update directive to prevent recurrence.

---

## Key Files Reference

| Path | Purpose |
|------|---------|
| `execution/INDEX.md` | Script catalog—check before creating new scripts |
| `skills/SKILLS_INDEX.md` | Specialized task modules |
| `directives/discovery_engine_master_directive.md` | Discovery workflow SOP |
| `directives/system_validation_master.md` | Validation SOP |
| `DiscoveryEngine/config/28pair_discovery.json` | All 28 major forex pairs config |
| `decisions.md` | Architectural decision log—consult for design rationale |
