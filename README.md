# MT5-AlgoLab

**Automated NNFX Strategy Discovery & Backtesting System for MetaTrader 5**

A systematic approach to discovering and validating profitable trading strategies using the No Nonsense Forex (NNFX) methodology. This system automates the full pipeline from indicator screening to portfolio backtesting.

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Verify MT5 connection (MT5 terminal must be running)
python DiscoveryEngine/health_check.py

# 3. Run discovery for a category
python execution/run_discovery.py --category crypto --timeframe H1
```

---

## 📁 Project Structure

```
MT5-AlgoLab/
├── DiscoveryEngine/           # Strategy discovery (Python + MT5 API)
│   ├── bridge/mt5_client.py   # MT5 terminal communication
│   ├── logic/nnfx_validation.py # NNFX rules & robustness validation
│   ├── main_*.py              # Stage-specific analyzers
│   └── config/*.json          # Discovery configurations
│
├── StrategyFactory/           # Deep backtesting with money management
│   ├── backtesting/engine.py  # Full position engine & metrics
│   ├── strategies/            # Strategy implementations
│   └── risk/exposure_manager.py # Currency exposure limits
│
├── execution/                 # Orchestration scripts
│   ├── indicators_library.py  # 42 Python-native indicators
│   ├── run_discovery.py       # Unified NNFX discovery pipeline
│   └── INDEX.md               # Script catalog
│
├── directives/                # Standard Operating Procedures
├── database/                  # Discovery results storage
├── output/                    # Generated reports and portfolios
└── live/                      # Live trading components
```

---

## ⚙️ NNFX 5-Stage Discovery Pipeline

The discovery process follows the NNFX methodology:

| Stage | Purpose | Analyzer |
|-------|---------|----------|
| 1. **Trigger** | Find entry signals | `main_trigger_analyzer.py` |
| 2. **Confirmation** | Filter false signals | `main_confirmation_analyzer.py` |
| 3. **Baseline** | Trend alignment | `main_baseline_analyzer.py` |
| 4. **Volume** | Volatility confirmation | `main_volume_analyzer.py` |
| 5. **Exit** | Dynamic SL/TP optimization | `main_exit_analyzer.py` |

Each stage builds on previous results via progressive filtering.

---

## 📋 Common Commands

| Task | Command |
|------|---------|
| Health check | `python DiscoveryEngine/health_check.py` |
| Category discovery | `python execution/run_discovery.py --category crypto --timeframe H1` |
| Single pair discovery | `python execution/run_discovery.py --symbol EURUSD.sim --timeframe H4` |
| Run tests | `python DiscoveryEngine/run_tests.py` |
| Portfolio backtest | `python execution/run_optimized_portfolio.py` |
| View results | `python execution/show_discovery_results.py --days 7` |

---

## 🔧 Multi-Timeframe Discovery

Run discovery in parallel terminals for each timeframe:

```powershell
# Terminal 1
python execution/run_discovery.py --category crypto --timeframe H1

# Terminal 2
python execution/run_discovery.py --category crypto --timeframe H4

# Terminal 3
python execution/run_discovery.py --category crypto --timeframe D1

# Merge results
python execution/merge_candidates.py
```

---

## 📊 Indicators Library

`execution/indicators_library.py` provides 42 native Python indicators:

| Category | Indicators |
|----------|------------|
| **Trend** | ALMA, JMA, TEMA, DEMA, KAMA, Hull MA, ZLEMA |
| **Momentum** | RSI, CCI, TRIX, ROC, Williams %R, Stochastic |
| **Volatility** | ATR, Keltner, Donchian, Bollinger |
| **Volume** | OBV, MFI, AD, Force Index |

### 🔌 Custom Indicators

Extend the built-in library with your own custom Python indicators without modifying core code. Custom indicators are automatically discovered from `~/.mt5algolab/indicators/` and appear alongside built-in indicators in discovery results.

**Use Cases:**
- Test proprietary indicator strategies
- Replicate specific NNFX methodologies
- Experiment with custom signal calculations

📖 **[See Custom Indicators Guide](docs/CUSTOM_INDICATORS.md)** for setup instructions, templates, and examples.

---

## ⚠️ Requirements

- **Python 3.9+**
- **MetaTrader 5 Terminal** (must be running for all operations)
- MT5 Python package: `pip install MetaTrader5`

> [!WARNING]
> **RSI EXCLUSION:** Do NOT use RSI as a Trigger or Exit indicator. It generates zero-trade strategies in the current implementation.

---

## 📖 Documentation

| Document | Purpose |
|----------|---------|
| `directives/discovery_engine_master_directive.md` | Discovery workflow SOP |
| `directives/system_validation_master.md` | Validation SOP |
| `execution/INDEX.md` | Script catalog |
| `DiscoveryEngine/config/28pair_discovery.json` | All 28 major forex pairs config |

---

## 🏗️ Architecture: DOE Model

This project uses a 3-layer separation of concerns:

- **D — Directives** (`directives/*.md`): SOPs defining goals, inputs, and outputs
- **O — Orchestration**: AI-assisted routing and decision-making
- **E — Execution** (`execution/*.py`): Deterministic Python scripts for heavy lifting

---

## 📜 License

Private repository. All rights reserved.
