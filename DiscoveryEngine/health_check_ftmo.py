"""
FTMO Comprehensive Health Check
Verifies MT5 connectivity and data flow for all 44 FTMO symbols.
"""
import sys
import time
import json
from pathlib import Path
from collections import defaultdict
import site

# Add user site-packages to path (for MetaTrader5 package)
user_site = site.getusersitepackages()
if user_site not in sys.path:
    sys.path.append(user_site)

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

discovery_dir = project_root / "DiscoveryEngine"
if str(discovery_dir) not in sys.path:
    sys.path.append(str(discovery_dir))

from bridge.mt5_client import MT5Client

# FTMO Symbols by category (44 total)
FTMO_SYMBOLS = {
    "crypto": ["BTCF26"],
    "commodities": ["XAUG26", "XAUJ26", "USOILH26"],
    "indices": ["US500H26", "US100H26", "US30H26"],
    "spot_fx_tier1": [
        "EURUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD",
        "AUDCAD", "USDSEK", "AUDCHF", "CADCHF", "EURAUD",
        "EURCAD", "EURCHF", "EURNZD", "EURSEK", "NZDCAD", "NZDCHF"
    ],
    "spot_fx_tier2": [
        "GBPAUD", "GBPCAD", "GBPJPY", "GBPNZD", "GBPUSD",
        "GBPCHF", "EURGBP", "EURJPY", "AUDJPY", "CADJPY",
        "CHFJPY", "NZDJPY"
    ],
    "spot_fx_tier3": ["EURNOK", "USDZAR", "USDNOK"],
    "spot_fx_tier4": ["USDMXN"]
}

def test_mt5_connectivity():
    """Test basic MT5 connection."""
    print("\n" + "="*70)
    print("MT5 CONNECTIVITY TEST")
    print("="*70)

    start_time = time.time()
    try:
        client = MT5Client()
        if client.connect():
            elapsed = (time.time() - start_time) * 1000
            print(f"✓ MT5 TERMINAL: CONNECTED")
            print(f"  Connect Time: {elapsed:.2f}ms")

            if client.heartbeat():
                print(f"✓ HEARTBEAT: OK")
            else:
                print(f"✗ HEARTBEAT: FAILED")
                return False

            return True
        else:
            print("✗ MT5 TERMINAL: CONNECTION FAILED")
            return False
    except Exception as e:
        print(f"✗ MT5 TERMINAL: ERROR ({e})")
        return False

def test_symbol_data_flow(symbol, timeframe="H1", data_bars=10):
    """Test data flow for a single symbol."""
    try:
        client = MT5Client()
        if not client.connect():
            return {"success": False, "error": "Cannot connect to MT5"}

        # Add .sim suffix for FTMO environment
        ftmo_symbol = f"{symbol}.sim"

        # Request price data
        df = client.get_price_data(ftmo_symbol, timeframe=timeframe, count=data_bars)

        if df is not None and not df.empty:
            # Handle datetime index (may be numeric or datetime)
            first_idx = df.index[0]
            last_idx = df.index[-1]

            if hasattr(first_idx, 'strftime'):
                first_date = first_idx.strftime('%Y-%m-%d %H:%M:%S')
                last_date = last_idx.strftime('%Y-%m-%d %H:%M:%S')
            else:
                # Numeric timestamp - convert to datetime
                first_date = str(first_idx)
                last_date = str(last_idx)

            return {
                "success": True,
                "bars": len(df),
                "first_date": first_date,
                "last_date": last_date
            }
        else:
            return {"success": False, "error": "No data returned"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def test_all_symbols():
    """Test data flow for all 44 FTMO symbols."""
    print("\n" + "="*70)
    print("SYMBOL DATA FLOW TEST (44 FTMO Symbols)")
    print("="*70)

    results = defaultdict(lambda: {"tested": 0, "passed": 0, "failed": 0, "errors": []})
    all_passed = True

    total_symbols = sum(len(symbols) for symbols in FTMO_SYMBOLS.values())
    tested_count = 0

    for category, symbols in FTMO_SYMBOLS.items():
        print(f"\n--- {category.upper()} ({len(symbols)} symbols) ---")

        for symbol in symbols:
            tested_count += 1
            ftmo_symbol = f"{symbol}.sim"
            progress = f"[{tested_count}/{total_symbols}]"

            result = test_symbol_data_flow(symbol)

            if result["success"]:
                print(f"  {progress} ✓ {ftmo_symbol:15s} - {result['bars']} bars "
                      f"({result['first_date']} to {result['last_date']})")
                results[category]["tested"] += 1
                results[category]["passed"] += 1
            else:
                print(f"  {progress} ✗ {ftmo_symbol:15s} - FAILED: {result['error']}")
                results[category]["tested"] += 1
                results[category]["failed"] += 1
                results[category]["errors"].append({
                    "symbol": ftmo_symbol,
                    "error": result["error"]
                })
                all_passed = False

            # Small delay to avoid overwhelming MT5
            time.sleep(0.1)

    return all_passed, dict(results)

def print_summary(results):
    """Print test summary."""
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    total_tested = 0
    total_passed = 0
    total_failed = 0

    for category, stats in results.items():
        total_tested += stats["tested"]
        total_passed += stats["passed"]
        total_failed += stats["failed"]

        status = "✓ PASSED" if stats["failed"] == 0 else f"✗ {stats['failed']} FAILED"
        print(f"{category:20s}: {stats['tested']:2d} tested, "
              f"{stats['passed']:2d} passed, {stats['failed']:2d} failed - {status}")

        if stats["errors"]:
            for error in stats["errors"]:
                print(f"    - {error['symbol']}: {error['error']}")

    print("-" * 70)
    print(f"{'TOTAL':20s}: {total_tested:2d} tested, "
          f"{total_passed:2d} passed, {total_failed:2d} failed")

    if total_failed == 0:
        print("\n✓ ALL 44 FTMO SYMBOLS PASSED HEALTH CHECK")
        return True
    else:
        print(f"\n✗ {total_failed} SYMBOL(S) FAILED HEALTH CHECK")
        return False

def save_results(results, all_passed):
    """Save test results to JSON file."""
    output_file = project_root / ".tmp" / "ftmo_health_check_results.json"
    output_file.parent.mkdir(exist_ok=True)

    output_data = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "all_passed": all_passed,
        "categories": results,
        "total_symbols_tested": sum(stats["tested"] for stats in results.values()),
        "total_passed": sum(stats["passed"] for stats in results.values()),
        "total_failed": sum(stats["failed"] for stats in results.values())
    }

    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)

    print(f"\n✓ Results saved to: {output_file}")

def main():
    """Run comprehensive FTMO health check."""
    print("\n" + "="*70)
    print("FTMO COMPREHENSIVE HEALTH CHECK")
    print("Testing MT5 connectivity and data flow for all 44 FTMO symbols")
    print("="*70)

    # Test 1: MT5 Connectivity
    if not test_mt5_connectivity():
        print("\n✗ MT5 CONNECTION FAILED - Cannot proceed with symbol tests")
        sys.exit(1)

    # Test 2: All 44 Symbols
    all_passed, results = test_all_symbols()

    # Print summary
    success = print_summary(results)

    # Save results
    save_results(results, all_passed)

    # Exit with appropriate code
    if success:
        print("\n" + "="*70)
        print("✓ FTMO HEALTH CHECK: PASSED")
        print("="*70 + "\n")
        sys.exit(0)
    else:
        print("\n" + "="*70)
        print("✗ FTMO HEALTH CHECK: FAILED")
        print("="*70 + "\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
