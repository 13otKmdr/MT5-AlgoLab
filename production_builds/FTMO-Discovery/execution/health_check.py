"""
Health Check Script for FTMO Discovery Engine
Validates MT5 connectivity and symbol availability.
"""

import sys
from pathlib import Path
from datetime import datetime

try:
    import MetaTrader5 as mt5
except ImportError:
    print("❌ MetaTrader5 package not installed")
    print("   Run: pip install MetaTrader5")
    sys.exit(1)

# Add parent directory to path for lib imports
sys.path.insert(0, str(Path(__file__).parent.parent / "lib"))

try:
    from symbol_normalizer import SymbolNormalizer
except ImportError:
    print("⚠️  SymbolNormalizer not available")
    SymbolNormalizer = None

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


def check_mt5_connection() -> bool:
    """Test connection to MT5 terminal."""
    print("\n" + "=" * 50)
    print("🔍 MT5 Connection Health Check")
    print("=" * 50)
    
    # Initialize MT5
    if not mt5.initialize():
        print(f"❌ Failed to initialize MT5")
        print(f"   Error: {mt5.last_error()}")
        return False
    
    print("✅ MT5 initialized successfully")
    
    # Get account info
    account_info = mt5.account_info()
    if account_info is None:
        print("❌ Failed to get account info")
        mt5.shutdown()
        return False
    
    print(f"✅ Connected to account: {account_info.login}")
    print(f"   Server: {account_info.server}")
    print(f"   Balance: {account_info.balance} {account_info.currency}")
    print(f"   Leverage: 1:{account_info.leverage}")
    
    return True


def check_symbol_availability() -> dict:
    """Check how many FTMO symbols are available."""
    print("\n" + "=" * 50)
    print("📊 Symbol Availability Check")
    print("=" * 50)
    
    # Get all symbols
    symbols = mt5.symbols_get()
    if symbols is None:
        print("❌ Failed to get symbols")
        return {"total": 0, "visible": 0}
    
    total = len(symbols)
    visible = len([s for s in symbols if s.visible])
    
    print(f"✅ Total symbols available: {total}")
    print(f"   Visible in Market Watch: {visible}")
    
    # Check for .sim suffix (FTMO simulation accounts)
    sim_symbols = [s for s in symbols if ".sim" in s.name.lower()]
    if sim_symbols:
        print(f"   FTMO .sim symbols: {len(sim_symbols)}")
    
    # Sample symbol categories
    forex = [s for s in symbols if "USD" in s.name or "EUR" in s.name or "GBP" in s.name]
    indices = [s for s in symbols if "cash" in s.name.lower() or "US30" in s.name or "US100" in s.name]
    commodities = [s for s in symbols if "XAU" in s.name or "OIL" in s.name or "XAG" in s.name]
    
    print(f"\n   Sample category counts:")
    print(f"   - Forex-related: {len(forex)}")
    print(f"   - Indices: {len(indices)}")
    print(f"   - Commodities: {len(commodities)}")
    
    return {"total": total, "visible": visible, "sim": len(sim_symbols)}


def check_data_access() -> bool:
    """Test ability to fetch OHLCV data."""
    print("\n" + "=" * 50)
    print("📈 Data Access Check")
    print("=" * 50)

    # Initialize SymbolNormalizer if available
    normalizer = None
    if SymbolNormalizer is not None:
        mapping_path = CONFIG_DIR / "broker_symbol_mapping.json"
        if mapping_path.exists():
            try:
                normalizer = SymbolNormalizer(str(mapping_path))
                print("✅ Using centralized symbol mapping")
            except Exception as e:
                print(f"⚠️  Failed to initialize SymbolNormalizer: {e}")

    # Try common symbols (canonical names first, then broker-specific via SymbolNormalizer)
    canonical_symbols = ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD"]
    test_symbols = []

    for canonical in canonical_symbols:
        test_symbols.append(canonical)  # Add canonical name
        if normalizer:
            try:
                broker_symbol = normalizer.to_broker(canonical, broker="FTMO")
                if broker_symbol and broker_symbol != canonical:
                    test_symbols.append(broker_symbol)  # Add broker-specific variant
            except Exception:
                pass
        # Add legacy .sim suffix variants for compatibility
        test_symbols.append(f"{canonical}.sim")

    # Deduplicate while preserving order
    seen = set()
    test_symbols = [s for s in test_symbols if not (s in seen or seen.add(s))]

    for symbol in test_symbols:
        # Check if symbol exists
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is not None:
            # Enable symbol
            if not symbol_info.visible:
                mt5.symbol_select(symbol, True)

            # Try to get rates
            rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 100)
            if rates is not None and len(rates) > 0:
                print(f"✅ {symbol}: {len(rates)} H1 bars available")
                print(f"   Latest close: {rates[-1]['close']}")
                return True

    print("❌ Could not fetch data for any test symbol")
    return False


def run_health_check():
    """Run complete health check."""
    print("\n" + "=" * 50)
    print(f"🏥 FTMO Discovery Engine - Health Check")
    print(f"   Timestamp: {datetime.now().isoformat()}")
    print("=" * 50)
    
    results = {
        "connection": False,
        "symbols": {},
        "data_access": False
    }
    
    # Run checks
    results["connection"] = check_mt5_connection()
    
    if results["connection"]:
        results["symbols"] = check_symbol_availability()
        results["data_access"] = check_data_access()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 Health Check Summary")
    print("=" * 50)
    
    all_passed = results["connection"] and results["data_access"]
    
    if all_passed:
        print("✅ All checks passed - System ready for discovery!")
    else:
        print("❌ Some checks failed - Please review errors above")
    
    # Shutdown MT5
    mt5.shutdown()
    
    return all_passed


if __name__ == "__main__":
    success = run_health_check()
    sys.exit(0 if success else 1)
