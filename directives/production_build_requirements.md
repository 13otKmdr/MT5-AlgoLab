# Production Build Requirements

Standard Operating Procedure for creating standalone production bots that work in isolation from the main repo.

## Required Fixes for Standalone Builds

When packaging a production build, ensure the following are addressed:

### 1. Remove Dead Plugin/Registry Code

The `mt5_client.py` may contain references to `IndicatorRegistry` that don't exist in standalone builds:

```python
# REMOVE THIS - IndicatorRegistry is not included in production builds
try:
    pass
    logger.info(f"Loaded {len(IndicatorRegistry.list_indicators())} indicators from plugins")
except Exception as e:
    logger.error(f"Failed to load indicator plugins: {e}")
```

Production builds use `IndicatorLibrary` directly in `strategy.py`, not the plugin registry.

### 2. Add Automatic Symbol Resolution

Different brokers use different symbol naming conventions:
- Standard: `EURUSD`
- Simulated: `EURUSD.sim`
- Micro: `EURUSDm`
- Raw spread: `EURUSD.raw`

**Required:** Add `resolve_symbol()` method to `MT5Client`:

```python
def resolve_symbol(self, symbol: str) -> Optional[str]:
    """
    Resolve a symbol name to the broker's actual symbol.
    Tries common suffixes like .sim, m, etc.
    """
    if symbol in self._symbol_cache:
        return self._symbol_cache[symbol]

    # Try exact match first
    if mt5.symbol_select(symbol, True):
        self._symbol_cache[symbol] = symbol
        return symbol

    # Try common broker suffixes
    suffixes = ['.sim', 'm', '.a', '.i', '_SB', '.raw', '.pro']
    for suffix in suffixes:
        test_symbol = symbol + suffix
        if mt5.symbol_select(test_symbol, True):
            logger.info(f"Resolved {symbol} -> {test_symbol}")
            self._symbol_cache[symbol] = test_symbol
            return test_symbol

    logger.error(f"Could not resolve symbol {symbol}")
    self._symbol_cache[symbol] = None
    return None
```

And update `get_price_data()` to use it:

```python
# Instead of: mt5.symbol_select(symbol, True)
actual_symbol = self.resolve_symbol(symbol)
if actual_symbol is None:
    return None
rates = mt5.copy_rates_from_pos(actual_symbol, tf, start_pos, count)
```

Don't forget to add `self._symbol_cache = {}` in `__init__`.

## Pre-Deployment Checklist

Before marking a production build as ready:

- [ ] `requirements.txt` includes: MetaTrader5, pandas, numpy, ta
- [ ] No imports from parent directories (e.g., `from DiscoveryEngine...`)
- [ ] No references to `IndicatorRegistry` or plugin system
- [ ] `resolve_symbol()` implemented for broker compatibility
- [ ] `run_bot.bat` uses `--dry-run` by default for safety
- [ ] Bot runs successfully on target broker without config changes

## Known Broker Suffixes

| Broker Type | Suffix Example |
|-------------|----------------|
| Demo/Sim | `.sim` |
| Micro accounts | `m` |
| Standard | (none) |
| ECN/Raw | `.raw`, `.pro` |
| CFD variants | `.a`, `.i` |
| Spread betting | `_SB` |

## Incident Log

### 2026-01-26: spot_fx_all_tiers_H1 Build
**Issue:** Bot failed with "IndicatorRegistry not defined" and "Failed to select symbol"
**Root Cause:**
1. Dead code referencing non-existent plugin registry
2. Broker uses `.sim` suffix on all symbols
**Fix:** Removed dead code, added `resolve_symbol()` with suffix auto-detection
