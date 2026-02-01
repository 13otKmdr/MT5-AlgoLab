---
description: Run NNFX discovery for any asset category and timeframe with strict reporting
---

# Unified Discovery Workflow

## Checklist
1. **Prepare Environment**: Ensure MT5 is running and Python environment is active.
2. **Execute Discovery**: Run `execution/run_discovery.py` with detailed logging enabled.
3. **Capture Metrics**: Collect specific metrics for both Discovery and Strategy stages.
4. **Format Output**: Generate a JSON report strictly following the defined schema.
5. **Validate**: Verify field names and data types before presenting final results.

## Execution

### Standard Command
```powershell
python execution/run_discovery.py --category <CATEGORY> [--timeframe <TF>] [--run-backtest]
```

### Examples
- **Crypto Full**: `python execution/run_discovery.py --category crypto --run-backtest`
- **Commodities H4**: `python execution/run_discovery.py --category commodities --timeframe H4 --run-backtest`

## Metrics to Report Per Run

### Discovery Stage
- `bars_tested` (`integer`): Number of bars tested.
- `trades` (`integer`): Number of trades identified.
- `win_rate` (`float`): Win rate.

### Strategy Stage
- `bars_tested` (`integer`): Number of bars tested.
- `trades` (`integer`): Number of trades identified.
- `win_rate` (`float`): Win rate.
- `profit_factor` (`float`): Profit factor.
- `sharpe_ratio` (`float`): Sharpe ratio.
- `pl_percent` (`float`): Profit/loss percentage.
- `drawdown` (`float`): Drawdown.

*Note: If a stage is skipped or fails, populate metrics as `null` or `0` and set the `error` field.*

## Output Format Settings

**Schema:**
```json
[
  {
    "discovery": {
      "bars_tested": <integer>,
      "trades": <integer>,
      "win_rate": <float>,
      "error": <string | null>
    },
    "strategy": {
      "bars_tested": <integer>,
      "trades": <integer>,
      "win_rate": <float>,
      "profit_factor": <float>,
      "sharpe_ratio": <float>,
      "pl_percent": <float>,
      "drawdown": <float>,
      "error": <string | null>
    }
  }
]
```

**Validation Rule:**
After generating the report, validate in 1-2 lines that field names, data types, and schema consistency are respected. If validation fails, correct and re-validate.
