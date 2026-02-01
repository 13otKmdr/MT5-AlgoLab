import MetaTrader5 as mt5
import pandas as pd

if not mt5.initialize():
    print("initialize() failed, error code =", mt5.last_error())
    quit()

symbols = mt5.symbols_get()
if symbols is None:
    print("No symbols found")
    mt5.shutdown()
    quit()

print(f"Total symbols found: {len(symbols)}")
# Print first 20 symbols
for s in symbols[:20]:
    print(s.name)

mt5.shutdown()
