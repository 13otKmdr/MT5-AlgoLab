# Symbol Normalization System

Standard Operating Procedure for handling broker-specific symbol naming conventions across the MT5-AlgoLab system.

## Overview

Different brokers use different symbol naming conventions:
- **FTMO**: `EURUSD.sim` (demo/sim suffix)
- **FXPro**: `EURUSDm` (micro lots)
- **OANDA**: `EUR_USD` (underscore separator)
- **Futures**: `BTCF26`, `XAUG26` (contract codes)
- **IC Markets**: `EURUSD` (standard naming)

The symbol normalization system provides a unified canonical naming convention that works across all brokers, enabling:
- Seamless migration between brokers
- Consistent discovery results regardless of broker
- Single strategy configuration for multiple deployment targets

## Canonical Symbol Convention

| Category | Canonical Format | Examples |
|----------|-----------------|----------|
| **Forex Majors** | 6 chars (base+quote) | `EURUSD`, `GBPUSD`, `USDJPY` |
| **Forex Minors** | 6 chars (base+quote) | `EURGBP`, `GBPJPY`, `AUDJPY` |
| **Forex Exotics** | 6 chars (base+quote) | `USDTRY`, `USDMXN`, `EURNOK` |
| **Commodities** | Descriptive names | `XAUUSD`, `XAGUSD`, `USOIL` |
| **Indices** | Standard names | `US500`, `US100`, `US30`, `GER40` |
| **Crypto** | Base+USD | `BTCUSD`, `ETHUSD`, `LTCUSD` |

## Architecture

### Components

1. **SymbolNormalizer** (`DiscoveryEngine/bridge/symbol_normalizer.py`)
   - Core conversion engine
   - Maps broker-specific ↔ canonical symbols
   - Singleton pattern with global instance

2. **Broker Mapping Config** (`DiscoveryEngine/config/broker_symbol_mapping.json`)
   - Centralized mapping database
   - Per-broker variant definitions
   - Canonical symbol lists by category

3. **Symbol Config** (`execution/symbol_config.py`)
   - Environment-aware symbol utility
   - Integrates with SymbolNormalizer
   - Handles FTMO VPS vs local environments

### Data Flow

```
Discovery Pipeline (uses canonical)
          ↓
SymbolNormalizer.to_broker()
          ↓
MT5Client.resolve_symbol()
          ↓
MT5 Terminal (broker-specific)
```

```
MT5 Terminal (broker-specific)
          ↓
MT5Client.resolve_symbol()
          ↓
SymbolNormalizer.to_canonical()
          ↓
Strategy/Discovery (uses canonical)
```

## Usage Examples

### Basic Conversion

```python
from DiscoveryEngine.bridge.symbol_normalizer import SymbolNormalizer

# Initialize
normalizer = SymbolNormalizer('DiscoveryEngine/config/broker_symbol_mapping.json')

# Convert broker-specific to canonical
canonical = normalizer.to_canonical('EURUSD.sim')  # Returns: 'EURUSD'
canonical = normalizer.to_canonical('EURUSDm')     # Returns: 'EURUSD'
canonical = normalizer.to_canonical('BTCF26')      # Returns: 'BTCUSD'
canonical = normalizer.to_canonical('EUR_USD')     # Returns: 'EURUSD'

# Convert canonical to broker-specific
ftmo_sym = normalizer.to_broker('EURUSD', broker_id='ftmo')     # Returns: 'EURUSD.sim'
fxpro_sym = normalizer.to_broker('EURUSD', broker_id='fxpro')   # Returns: 'EURUSDm'
oanda_sym = normalizer.to_broker('EURUSD', broker_id='oanda')   # Returns: 'EUR_USD'
futures_sym = normalizer.to_broker('BTCUSD', broker_id='futures') # Returns: 'BTCF26'
```

### Environment-Aware Usage

```python
from execution.symbol_config import get_symbol, get_canonical_symbol, get_broker_symbol

# Get symbol for current environment (local vs FTMO VPS)
symbol = get_symbol("EURUSD")  # Local: "EURUSD", FTMO VPS: "EURUSD.sim"

# Convert broker-specific to canonical
canonical = get_canonical_symbol("EURUSD.sim")  # Returns: "EURUSD"
canonical = get_canonical_symbol("BTCF26")      # Returns: "BTCUSD"

# Convert canonical to broker-specific
broker_sym = get_broker_symbol("EURUSD", broker_id="ftmo")  # Returns: "EURUSD.sim"
```

### Discovery Pipeline Integration

```python
from execution.symbol_config import get_canonical_symbols

# Convert discovery results to canonical symbols
broker_symbols = ["EURUSD.sim", "GBPUSD.sim", "BTCF26"]
canonical_symbols = get_canonical_symbols(broker_symbols)
# Returns: ["EURUSD", "GBPUSD", "BTCUSD"]

# Use in CATEGORY_SYMBOLS configuration
CATEGORY_SYMBOLS = {
    'spot_fx_tier1': get_canonical_symbols([
        'EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF'
    ])
}
```

## Configuration Guide

### Adding a New Broker

Edit `DiscoveryEngine/config/broker_symbol_mapping.json`:

```json
{
  "broker_variants": {
    "new_broker_id": {
      "name": "New Broker Name",
      "description": "Broker description",
      "suffix": ".suffix",
      "variant_mappings": {
        "EURUSD.suffix": "EURUSD",
        "GBPUSD.suffix": "GBPUSD",
        "BTCUSD.suffix": "BTCUSD"
      }
    }
  }
}
```

### Adding New Symbols

1. Add to appropriate category under `canonical_symbols`
2. Add variant mappings for each broker under `broker_variants`

Example: Adding NZDCHF to a new broker:

```json
{
  "canonical_symbols": {
    "forex_minors": [
      "NZDCHF"
    ]
  },
  "broker_variants": {
    "ftmo": {
      "variant_mappings": {
        "NZDCHF.sim": "NZDCHF"
      }
    }
  }
}
```

## MT5Client Integration

The `MT5Client.resolve_symbol()` method automatically uses the symbol mapping:

```python
# In MT5Client.get_price_data()
def get_price_data(self, symbol: str, timeframe, count):
    # Resolve symbol using mapping
    actual_symbol = self.resolve_symbol(symbol)

    if actual_symbol is None:
        logger.error(f"Could not resolve symbol {symbol}")
        return None

    # Use resolved symbol for MT5 calls
    rates = mt5.copy_rates_from_pos(actual_symbol, timeframe, 0, count)
    return rates
```

## Supported Brokers

| Broker ID | Name | Pattern | Example |
|-----------|------|---------|---------|
| `ftmo` | FTMO Proprietary Trading | `.sim` suffix | `EURUSD.sim` |
| `icmarkets` | IC Markets | No suffix (standard) | `EURUSD` |
| `pepperstone` | Pepperstone | No suffix (standard) | `EURUSD` |
| `fxpro` | FXPro | `m` suffix (micro lots) | `EURUSDm` |
| `oanda` | OANDA | Underscore separator | `EUR_USD` |
| `futures` | CME/CBOT Futures | Contract codes | `BTCF26`, `XAUG26` |

### Futures Contract Codes

| Code | Month | Example |
|------|-------|---------|
| F | January | `BTCF26` |
| G | February | `BTCG26` |
| H | March | `XAUG26`, `USOILH26` |
| J | April | `BTCJ26` |
| K | May | `BTCK26` |
| M | June | `BTCM26` |
| N | July | `BTCN26` |
| Q | August | `XAUG26` |
| U | September | `BTCU26` |
| V | October | `BCTV26` |
| X | November | `BTCX26` |
| Z | December | `BTCZ26` |

## Discovery Pipeline Usage

The discovery pipeline uses canonical symbols internally:

1. **Input**: Canonical symbols in config (e.g., `EURUSD`)
2. **Normalization**: `SymbolNormalizer.to_broker()` converts to broker-specific
3. **MT5 Query**: Broker-specific symbol used for data fetch
4. **Output**: Results stored with canonical symbol names

```bash
# Discovery uses canonical symbols
python execution/run_discovery.py --category spot_fx_tier1 --timeframe H4

# Output files use canonical symbols
# DiscoveryEngine/database/volume_analysis_spot_fx_tier1_H4.json
# {
#   "EURUSD": { ... },  # Canonical, not EURUSD.sim
#   "GBPUSD": { ... }
# }
```

## Production Build Integration

Production builds should import and use the centralized `SymbolNormalizer`:

```python
# In production build mt5_client.py
from DiscoveryEngine.bridge.symbol_normalizer import get_normalizer

class MT5Client:
    def __init__(self):
        self.normalizer = get_normalizer()

    def resolve_symbol(self, symbol: str) -> Optional[str]:
        # Try canonical conversion first
        canonical = self.normalizer.to_canonical(symbol)

        # Then convert to broker-specific
        broker_symbol = self.normalizer.to_broker(canonical, broker_id='ftmo')

        # Verify symbol exists in MT5
        if mt5.symbol_select(broker_symbol, True):
            return broker_symbol

        return None
```

## Pre-Deployment Checklist

Before deploying to a new broker:

- [ ] Verify broker symbols added to `broker_symbol_mapping.json`
- [ ] Run `python DiscoveryEngine/bridge/symbol_normalizer.py` to test mappings
- [ ] Confirm `MT5Client.resolve_symbol()` returns correct symbols
- [ ] Test discovery pipeline outputs canonical symbols
- [ ] Verify production build imports `SymbolNormalizer`
- [ ] Run `pytest tests/test_symbol_normalizer.py -v`

## Troubleshooting

### Common Issues

**Issue**: Symbol not found error
```
Error: Failed to select symbol EURUSD
```
**Solution**:
1. Check if broker suffix is correct in mapping
2. Verify symbol exists in MT5 Market Watch
3. Test with `normalizer.to_broker('EURUSD', broker_id='your_broker')`

**Issue**: Discovery results show broker-specific symbols
```
Found candidates for EURUSD.sim instead of EURUSD
```
**Solution**:
1. Verify `symbol_config.py` is being used in `run_discovery.py`
2. Check `get_canonical_symbol()` is called before saving results
3. Ensure `SymbolNormalizer` is available (no import errors)

**Issue**: Canonical symbol not recognized
```
No mapping found for SYMBOLNAME
```
**Solution**:
1. Add symbol to `canonical_symbols` in config
2. Add variant mappings for each broker
3. Reload config: `normalizer.reload_config()`

### Debug Commands

```python
# Test symbol normalization
python DiscoveryEngine/bridge/symbol_normalizer.py

# Test symbol config
python execution/symbol_config.py

# Verify mappings
python -c "
from DiscoveryEngine.bridge.symbol_normalizer import get_normalizer
n = get_normalizer()
print('Supported brokers:', n.get_supported_brokers())
print('FTMO info:', n.get_broker_info('ftmo'))
"
```

## Incident Log

### 2026-01-26: Partial .sim Support Extension
**Issue**: Discovery pipeline only supported `.sim` suffix, failed with other brokers
**Root Cause**: Hardcoded suffix logic in `MT5Client.resolve_symbol()`
**Fix**: Implemented full `SymbolNormalizer` with broker mapping file

### 2026-02-01: Canonical Symbol Standardization
**Issue**: Discovery results mixed broker-specific and canonical symbols
**Root Cause**: Inconsistent use of normalization across pipeline stages
**Fix**: Updated `run_discovery.py` to use canonical symbols throughout, integrated with `symbol_config.py`

## Best Practices

1. **Always use canonical symbols internally** - Convert to broker-specific only at MT5 interface
2. **Store canonical in databases** - Enables broker-agnostic historical analysis
3. **Document custom brokers** - Add mappings to config file with clear descriptions
4. **Test after mapping changes** - Run unit tests and discovery validation
5. **Use environment-aware functions** - `symbol_config.py` handles local vs VPS automatically

## References

- **Implementation**: `DiscoveryEngine/bridge/symbol_normalizer.py`
- **Configuration**: `DiscoveryEngine/config/broker_symbol_mapping.json`
- **Integration**: `execution/symbol_config.py`
- **Unit Tests**: `tests/test_symbol_normalizer.py`
- **Production Build Directive**: `directives/production_build_requirements.md`
