# Spot FX All Tiers H1 - Production Build

Self-contained trading bot for 9 validated NNFX strategies across all Spot FX tiers.

## Validated Strategies

| Symbol | Trigger | Confirmation | Baseline | Exit | Pips | WR | OS Pips |
|--------|---------|--------------|----------|------|------|-----|---------|
| EURUSD | TRIX | ADX | HullMA | ALMA | 410.4 | 72.7% | 73.0 |
| GBPJPY | CCI | Stochastic | HullMA | ALMA | 404.4 | 50.8% | 14.5 |
| CADJPY | CCI | DMI | ZLEMA | TRIX | 233.7 | 59.6% | 12.1 |
| CHFJPY | TRIX | ADX | HullMA | TRIX | 232.7 | 62.1% | 235.6 |
| AUDCAD | Momentum | Stochastic | SMA | ALMA | 151.6 | 53.7% | 66.4 |
| EURJPY | TRIX | ADX | ZLEMA | TRIX | 146.9 | 58.6% | 55.2 |
| USDCZK | Aroon | ADX | EMA | TRIX | 141.3 | 57.8% | 49.2 |
| USDSGD | DMI | ADX | SMA | ALMA | 78.6 | 55.6% | 10.1 |
| EURGBP | Aroon | ADX | ZLEMA | TRIX | 64.3 | 48.3% | 43.2 |

All strategies passed:
- IS/OS Validation (70%/30% split)
- Monte Carlo Stress Test (0% Risk of Ruin)
- News Filter enabled for H1 timeframe

## Quick Start

```powershell
# Install dependencies
pip install -r requirements.txt

# Run in dry-run mode (no real trades)
python main.py --dry-run

# Run in LIVE mode (executes real trades)
python main.py

# Run in LIVE mode with custom lot size
python main.py --lot-size 0.1
```

### Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--dry-run` | off | Run without executing real trades |
| `--lot-size` | 0.01 | Lot size per trade |
| `--config` | config/strategies.json | Path to strategy config |

## Requirements

- Windows OS
- MetaTrader 5 Terminal (running)
- Python 3.9+

## Broker Compatibility

The bot automatically detects your broker's symbol naming convention. Supports:
- Standard: `EURUSD`
- Simulated: `EURUSD.sim`
- Micro: `EURUSDm`
- ECN/Raw: `EURUSD.raw`, `EURUSD.pro`

No config changes needed - symbols are resolved automatically on first run.

## Files

```
spot_fx_all_tiers_H1/
├── config/
│   └── strategies.json    # Strategy configurations
├── lib/
│   ├── indicators.py      # 42 Python indicators
│   ├── mt5_client.py      # MT5 connection
│   ├── strategy.py        # NNFX strategy engine
│   └── __init__.py
├── main.py                # Bot entry point
├── requirements.txt
├── run_bot.bat
└── README.md
```

## Generated

- **Date:** 2026-01-25
- **Source:** Combined Spot FX Tier 1-4 Discovery + Strategy Factory Validation
