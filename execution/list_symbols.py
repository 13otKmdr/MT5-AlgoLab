import MetaTrader5 as mt5
import sys

if not mt5.initialize():
    print(f"initialize() failed, error code = {mt5.last_error()}")
    sys.exit(1)

symbols = mt5.symbols_get()
search_terms = ['XAU', 'OIL']
found = []
if symbols:
    for s in symbols:
        if any(term in s.name for term in search_terms):
            found.append(s.name)
    
    print(f"Found {len(found)} matching symbols:")
    for name in found:
        print(name)
else:
    print("No symbols found.")

mt5.shutdown()
