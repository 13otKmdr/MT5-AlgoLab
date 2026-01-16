---
name: mt5-discovery-worker
description: MT5 Terminal setup for Discovery Engine using the MetaTrader5 Python package
---

# MT5 Discovery Worker

This skill manages the MT5 side of the Discovery Engine. For **built-in indicators** (RSI, MACD, etc.), the MetaTrader5 Python package connects directly to the MT5 terminal - **no EA required**.

## Setup for Built-in Indicators

1. **MT5 Terminal**: Ensure MT5 terminal is running and logged into an account.
2. **Indicator Catalog**: Built-in indicators (RSI, MACD, Stochastic, ADX, etc.) are available by default.
3. **Python Package**: Install via `pip install MetaTrader5`.

## Verification
Run the health check to verify connectivity:
```bash
python DiscoveryEngine/health_check.py --mode all
```

Expected output:
- ✅ MT5 connection successful
- ✅ Price data retrieval working
- ✅ Indicator handles created successfully

## Custom Indicators (Advanced)
For custom `.ex5` indicators, you would need a bridge EA. See the LogicLink implementation for details.

## Key Files
- `DiscoveryEngine/bridge/mt5_client.py`: Python wrapper for MetaTrader5 package.
