# FTMO Discovery & Optimization Engine

A standalone system to discover optimal trading instruments from FTMO's allowed list and find the best indicator combinations for each instrument.

## Quick Start

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run health check (verify MT5 connection)
python execution/health_check.py

# 3. Scan available symbols
python execution/scan_ftmo_symbols.py

# 4. Score instruments by tradability
python execution/score_instruments.py

# 5. Run discovery on top-ranked symbols
python execution/discovery_engine.py --symbol EURUSD --timeframe H1

# 6. Optimize discovered combinations
python execution/optimizer.py --symbol EURUSD --indicators EMA RSI --timeframe H1
```

## Project Structure

```
FTMO-Discovery/
├── execution/           # Python scripts (the muscle)
│   ├── health_check.py      # Verify MT5 connectivity
│   ├── scan_ftmo_symbols.py # Discover available symbols
│   ├── score_instruments.py # Rank instruments by tradability
│   ├── discovery_engine.py  # Test indicator combinations
│   └── optimizer.py         # Fine-tune parameters
├── config/              # Configuration files
│   ├── ftmo_instruments.json    # FTMO symbol list
│   ├── indicators.json          # Indicator library
│   └── optimization_params.json # Optimization settings
├── output/              # Results
│   ├── instrument_scores/   # Ranked instruments
│   ├── optimization_results/# Best parameters per symbol
│   └── reports/             # Summary reports
├── directives/          # SOPs (optional)
├── .tmp/                # Ephemeral working files
└── requirements.txt     # Python dependencies
```

## Workflow

1. **Health Check** - Verify MT5 connection and symbol access
2. **Symbol Scan** - Match FTMO instruments to MT5 Market Watch
3. **Instrument Scoring** - Rank by spread, volatility, liquidity
4. **Discovery** - Test indicator combinations on top instruments
5. **Optimization** - Walk-forward parameter tuning
6. **Report** - Generate final rankings with FTMO compliance status

## FTMO Compliance

The system automatically checks results against FTMO rules:
- Max daily loss: 5%
- Max total loss: 10%
- Minimum trading days: 4
- Profit target: 10%

## Configuration

### Adding New Indicators

Edit `config/indicators.json` to add new indicators:

```json
{
  "name": "MyIndicator",
  "params": {"period": [10, 20, 30]},
  "description": "Custom indicator"
}
```

### Adjusting Scoring Weights

Edit `config/optimization_params.json` to change how instruments are ranked:

```json
"instrument_scoring": {
  "spread_weight": 0.30,
  "volatility_weight": 0.25,
  ...
}
```

## Production Deployment

When ready for production, copy to:
```
MT5-AlgoLab/production_builds/FTMO-Discovery/
```

## Note

This is a standalone FTMO-specific discovery build. For the main NNFX discovery pipeline supporting all categories (crypto, commodities, indices, forex), use `run_discovery.py` from the parent repository.
