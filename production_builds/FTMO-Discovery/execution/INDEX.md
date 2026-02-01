# Execution Script Index

Catalog of all scripts in the `execution/` directory.

| Script | Purpose | Example Usage |
|--------|---------|---------------|
| `health_check.py` | Verify MT5 connectivity and symbol access | `python health_check.py` |
| `scan_ftmo_symbols.py` | Discover FTMO symbols available in MT5 | `python scan_ftmo_symbols.py --dry-run` |
| `score_instruments.py` | Rank instruments by tradability metrics | `python score_instruments.py --top 20` |
| `discovery_engine.py` | Test indicator combinations via backtesting | `python discovery_engine.py --symbol EURUSD --timeframe H1` |
| `optimizer.py` | Fine-tune indicator parameters with walk-forward | `python optimizer.py --symbol EURUSD --indicators EMA RSI` |

## Workflow

The FTMO-Discovery system follows this sequence:

1. **Health Check** → Verify MT5 connectivity
2. **Symbol Scan** → Discover available FTMO symbols
3. **Instrument Scoring** → Rank by tradability metrics
4. **Discovery** → Test indicator combinations on top instruments
5. **Optimization** → Fine-tune parameters with walk-forward validation

## Script Dependencies

```
health_check.py        (standalone)
scan_ftmo_symbols.py   (standalone)
score_instruments.py   -> requires scan_ftmo_symbols.py output
discovery_engine.py    (standalone, but best after scoring)
optimizer.py           -> requires discovery_engine.py functions
```

## Common Flags

- `--dry-run` - Run without saving output
- `--test-mode` - Run with limited combinations (faster)
- `--symbol X` - Target specific symbol
- `--timeframe X` - Target specific timeframe (M5, M15, H1, H4, D1)

## Note

This is a standalone FTMO-specific discovery build. For the main NNFX discovery pipeline, use `run_discovery.py` from the parent repository.

---
*Last Updated: 2026-02-01*
