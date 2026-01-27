import MetaTrader5 as mt5
import sys

if not mt5.initialize():
    print(f"initialize() failed, error code = {mt5.last_error()}")
    sys.exit(1)

print("MT5 initialized successfully")
print(f"Terminal Info: {mt5.terminal_info()}")
mt5.shutdown()
