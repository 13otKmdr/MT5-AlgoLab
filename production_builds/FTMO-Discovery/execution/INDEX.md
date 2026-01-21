# Execution Script Index

Catalog of all scripts in the `execution/` directory.

| Script | Purpose | Example Usage |
|--------|---------|---------------|
| `health_check.py` | Verify MT5 connectivity and symbol access | `python health_check.py` |
| `scan_ftmo_symbols.py` | Discover FTMO symbols available in MT5 | `python scan_ftmo_symbols.py --dry-run` |
| `score_instruments.py` | Rank instruments by tradability metrics | `python score_instruments.py --top 20` |
| `discovery_engine.py` | Test indicator combinations via backtesting | `python discovery_engine.py --symbol EURUSD --timeframe H1` |
| `optimizer.py` | Fine-tune indicator parameters with walk-forward | `python optimizer.py --symbol EURUSD --indicators EMA RSI` |
| `run_pipeline.py` | Execute full discovery-to-optimization pipeline | `python run_pipeline.py --top-n 10 --timeframes H1 H4` |

## Script Dependencies

```
health_check.py        (standalone)
scan_ftmo_symbols.py   (standalone)
score_instruments.py   -> requires scan_ftmo_symbols.py output
discovery_engine.py    (standalone, but best after scoring)
optimizer.py           -> requires discovery_engine.py functions
run_pipeline.py        -> orchestrates all above scripts
```

## Common Flags

- `--dry-run` - Run without saving output
- `--test-mode` - Run with limited combinations (faster)
- `--symbol X` - Target specific symbol
- `--timeframe X` - Target specific timeframe (M5, M15, H1, H4, D1)
