import MetaTrader5 as mt5
import sys

if not mt5.initialize():
    print(f"initialize() failed, error code = {mt5.last_error()}")
    sys.exit(1)

category_symbols = ['EURUSD.sim', 'XAUG26.sim', 'XAUJ26.sim', 'USOILH26.sim']

for symbol in category_symbols:
    selected = mt5.symbol_select(symbol, True)
    if not selected:
        print(f"Failed to select {symbol} in Market Watch.")
        # Try to find it first
        info = mt5.symbol_info(symbol)
        if info is None:
            print(f"Symbol {symbol} not found at all.")
        else:
            print(f"Symbol {symbol} found but could not be selected.")
    else:
        print(f"Symbol {symbol} is selected in Market Watch.")
        # Test copy rates
        rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 10)
        if rates is None or len(rates) == 0:
            print(f"Failed to copy rates for {symbol}. Error: {mt5.last_error()}")
        else:
            print(f"Successfully copied {len(rates)} rates for {symbol}.")

mt5.shutdown()
