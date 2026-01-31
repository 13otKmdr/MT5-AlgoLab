"""
Health Check Script for Discovery Engine
Verifies MT5 connectivity and data flow using native MetaTrader5 package.
"""
import sys
import argparse
import time
import logging
from pathlib import Path

# Add project root to path
# We need to go up two levels: DiscoveryEngine -> MT5-AlgoLab
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

# Force add DiscoveryEngine to path to allow direct imports of bridge/logic
discovery_dir = project_root / "DiscoveryEngine"
if str(discovery_dir) not in sys.path:
    sys.path.append(str(discovery_dir))

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

try:
    from bridge.mt5_client import MT5Client
except ImportError:
    # If that fails for some reason (e.g. name conflict), try DiscoveryEngine prefix but that triggers __init__
    # So we prefer this way.
    logger.error("Could not import bridge.mt5_client even with DiscoveryEngine in path")
    raise

def check_connectivity():
    logger.info(f"Checking connectivity to MT5...")
    start_time = time.time()
    
    try:
        client = MT5Client()
        if client.connect():
            elapsed = (time.time() - start_time) * 1000
            print(f"MT5 TERMINAL: CONNECTED")
            print(f"CONNECT TIME: {elapsed:.2f}ms")
            
            if client.heartbeat():
                print(f"HEARTBEAT: OK")
            
            return True
        else:
            print("MT5 TERMINAL: CONNECTION FAILED")
            return False
    except Exception as e:
        print(f"MT5 TERMINAL: ERROR ({e})")
        return False

def check_data_flow(symbol="EURUSD", timeframe="H1"):
    logger.info(f"Checking data flow for {symbol}...")
    try:
        client = MT5Client()
        if not client.connect():
            print("DATA FLOW: FAILED (Cannot connect)")
            return False

        # Request rates to verify data access
        df = client.get_price_data(symbol, timeframe=timeframe, count=10)
        
        if df is not None and not df.empty:
            print(f"DATA FLOW: OK ({len(df)} bars received)")
            return True
        else:
            print("DATA FLOW: FAILED (No data returned)")
            return False

    except Exception as e:
        print(f"DATA FLOW: ERROR ({e})")
        return False

def main():
    parser = argparse.ArgumentParser(description="Discovery Engine Health Check")
    parser.add_argument("--mode", choices=["connectivity", "data", "all"], default="all")
    parser.add_argument("--symbol", default="EURUSD")
    
    args = parser.parse_args()
    
    success = True
    if args.mode in ["connectivity", "all"]:
        if not check_connectivity():
            success = False
            
    if success and args.mode in ["data", "all"]:
        if not check_data_flow(args.symbol):
            success = False
            
    if not success:
        sys.exit(1)
    
    print("\nSYSTEM HEALTH: OK")

if __name__ == "__main__":
    main()
