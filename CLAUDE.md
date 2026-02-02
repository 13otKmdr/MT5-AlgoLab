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
- Exit: 50% closed at TP1, SL moves to breakeven, remaining 50% via exit indicator or SL
- Tests exit indicators with parameter ranges (configured in `StrategyFactory/config/exit_options.json`)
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

### Python Indicators Library

`DiscoveryEngine/indicators/library.py` provides 50+ native Python indicators for fast discovery without MT5 context switching. The library is organized by category with class-based implementations:

**Import:**
```python
from DiscoveryEngine.indicators.library import IndicatorLibrary

# Use static methods for backward-compatible API
rsi_values = IndicatorLibrary.rsi(prices, period=14)
atr_values = IndicatorLibrary.atr(high, low, close, period=14)
```

**Categories:**
- **Trend (12 indicators):** SMA, EMA, SMMA, Hull MA, ALMA, JMA, TEMA, DEMA, KAMA, ZLEMA, T3, VWMA
- **Momentum (13 indicators):** RSI, Impulse MACD, TRIX, Stochastic, Williams %R, CCI, MFI, ROC, Momentum, QQE, PPO, Ultimate Oscillator, Fisher Transform
- **Volatility (10 indicators):** ATR, Keltner Width, Donchian Width, BB Width, Chaikin Volatility, Mass Index, Schaff Trend, Schaff Trend Cycle, Ulcer Index, Historical Volatility
- **Volume (7 indicators):** OBV, CMF, Volume Oscillator, Vortex, Klinger Oscillator, WAE, Waddah Attar Explosion

For detailed documentation on each indicator, see `DiscoveryEngine/indicators/INDICATOR_MAPPING.md`.

---

## 🔒 Security and Secret Management

> **CRITICAL:** Secrets (API keys, tokens, passwords) must NEVER be hardcoded in source code or committed to version control. This is a critical security vulnerability.

### Quick Security Guidelines

| Practice | Requirement |
|----------|-------------|
| **Store secrets in environment variables** | ✅ REQUIRED |
| **Use `.env` files for local development** | ✅ REQUIRED |
| **Never commit `.env` files** | ✅ REQUIRED (in `.gitignore`) |
| **Provide `.env.example` templates** | ✅ REQUIRED |
| **Never log/print secrets** | ✅ REQUIRED |
| **Use pre-commit hooks for secret detection** | ✅ RECOMMENDED |
| **Rotate secrets annually** | ✅ RECOMMENDED |

### What Constitutes a Secret

Any sensitive information that grants access to services or data:
- **API Keys:** OpenAI, Anthropic, GitHub, AWS, cloud services
- **OAuth Tokens:** GitHub personal access tokens, bearer tokens
- **Credentials:** Database passwords, MT5 account credentials
- **Private Keys:** SSH keys, cryptographic keys
- **Webhook URLs:** Slack/Discord webhooks with tokens

### Environment Variable Usage

**✅ CORRECT:**
```python
import os
api_key = os.getenv('OPENAI_API_KEY')
github_token = os.getenv('GITHUB_TOKEN')
```

**❌ WRONG:**
```python
api_key = "sk-proj-pyZjmq3XF0DJgFZTc7mXa2S8..."  # NEVER hardcode!
github_token = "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"
```

### Automated Safeguards

The codebase includes automated secret detection:
- **CI/CD Pipeline:** GitHub Actions scans all commits for secrets using trufflehog
- **Pre-Commit Hooks:** Detects secrets before commits (`.pre-commit-config.yaml`)
- **Git Exclusions:** `.gitignore` blocks `.env`, `*.pem`, `*.key`, and other secret files

### Setup Instructions

1. **Copy the environment template:**
   ```bash
   cp .auto-claude/.env.example .auto-claude/.env
   ```

2. **Edit `.auto-claude/.env` with your actual values:**
   ```bash
   # .auto-claude/.env
   OPENAI_API_KEY=sk-proj-your-actual-key-here
   GITHUB_TOKEN=gho_your-actual-token-here
   ```

3. **Load in Python:**
   ```python
   from dotenv import load_dotenv
   load_dotenv('.auto-claude/.env')
   ```

### Secret Scanning

Before committing changes, you can manually scan for secrets:

```bash
# Scan all files
trufflehog filesystem ./

# Scan git history
trufflehog git . --json

# Check .env is ignored
git check-ignore -v .auto-claude/.env
```

### Incident Response

If you accidentally commit a secret:
1. **Immediately revoke** the exposed secret in the service provider's console
2. **Generate a new secret** and update your environment
3. **Remove from git history** (see [directives/secret_management.md](directives/secret_management.md))
4. **Document the incident** in the project's incident log

### Documentation

For comprehensive secret management procedures, see:
- **[directives/secret_management.md](directives/secret_management.md)** - Full secret management SOP with testing requirements, rotation procedures, and incident response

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
| `directives/DO_NOT_USE_RSI.md` | Critical RSI exclusion warning |
| `directives/production_build_requirements.md` | Production build checklist & broker symbol resolution |
| `docs/symbol_normalization.md` | Multi-broker symbol normalization documentation |
| `DiscoveryEngine/config/broker_symbol_mapping.json` | Broker-to-canonical symbol mappings |
| `DiscoveryEngine/config/28pair_discovery.json` | All 28 major forex pairs config |
| `DiscoveryEngine/bridge/symbol_normalizer.py` | Symbol normalization engine |
| `execution/symbol_config.py` | Environment-aware symbol utilities |
| `production_builds/` | Deployment-ready builds for specific environments |
