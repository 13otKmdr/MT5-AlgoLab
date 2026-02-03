"""
Health Check Script for Discovery Engine
Verifies MT5 connectivity, data flow, and indicator loading using native MetaTrader5 package.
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

# Try to import MT5Client (may fail if MetaTrader5 not installed)
try:
    from bridge.mt5_client import MT5Client
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False
    logger.warning("MetaTrader5 not available - MT5 checks will be skipped")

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

def check_indicators():
    """Check if all ported indicators can be loaded."""
    logger.info("Checking indicator loading...")
    try:
        # Try to import and load indicators (requires all dependencies)
        from indicators import IndicatorRegistry

        # Load all indicators
        IndicatorRegistry.load_all()

        # Get list of indicators
        indicators = IndicatorRegistry.list_indicators()

        print(f"INDICATORS: LOADED ({len(indicators)} indicators)")

        # Show breakdown by category
        categories = {}
        for indicator_name in indicators:
            indicator = IndicatorRegistry.get(indicator_name)
            category = indicator.type if hasattr(indicator, 'type') else 'unknown'
            categories[category] = categories.get(category, 0) + 1

        print("INDICATOR BREAKDOWN:")
        for category, count in sorted(categories.items()):
            print(f"  {category.capitalize()}: {count}")

        return True

    except ImportError as e:
        # If dependencies are missing, use file-based verification
        logger.warning(f"Cannot import indicators ({e}), using file-based verification")
        return check_indicators_by_files()
    except Exception as e:
        print(f"INDICATORS: FAILED ({e})")
        import traceback
        traceback.print_exc()
        return False

def check_indicators_by_files():
    """Check indicator integration by verifying file structure."""
    try:
        import subprocess
        import os

        # Run the verification script (output goes directly to stdout)
        result = subprocess.run(
            [sys.executable, str(discovery_dir / "verify_indicator_integration.py")],
            timeout=30
        )

        # Return success if the script exited with code 0
        if result.returncode == 0:
            print(f"INDICATORS: VERIFIED (file-based check)")
            return True
        else:
            print(f"INDICATORS: FAILED (verification script returned {result.returncode})")
            return False

    except Exception as e:
        print(f"INDICATORS: FAILED ({e})")
        return False

def main():
    parser = argparse.ArgumentParser(description="Discovery Engine Health Check")
    parser.add_argument("--mode", choices=["connectivity", "data", "indicators", "all"], default="all")
    parser.add_argument("--symbol", default="EURUSD")

    args = parser.parse_args()

    success = True

    # Check indicators first (doesn't require MT5)
    if args.mode in ["indicators", "all"]:
        if not check_indicators():
            success = False

    # Check MT5 connectivity (only if MT5 is available)
    if MT5_AVAILABLE and args.mode in ["connectivity", "all"]:
        if not check_connectivity():
            success = False

    # Check data flow (only if MT5 is available)
    if MT5_AVAILABLE and success and args.mode in ["data", "all"]:
        if not check_data_flow(args.symbol):
            success = False

    if not success:
        sys.exit(1)

    print("\nSYSTEM HEALTH: OK")

if __name__ == "__main__":
    main()
