#!/usr/bin/env python3
"""Test script to verify SymbolNormalizer integration"""
import sys
from pathlib import Path

# Add lib directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "lib"))

try:
    from symbol_normalizer import SymbolNormalizer
    print("✅ SymbolNormalizer import successful")
except ImportError as e:
    print(f"❌ SymbolNormalizer import failed: {e}")
    sys.exit(1)

# Test initialization
config_path = Path(__file__).parent.parent / "config" / "broker_symbol_mapping.json"
try:
    normalizer = SymbolNormalizer(str(config_path))
    print("✅ SymbolNormalizer initialization successful")
except Exception as e:
    print(f"❌ SymbolNormalizer initialization failed: {e}")
    sys.exit(1)

# Test conversions
test_cases = [
    ("EURUSD.sim", "EURUSD", "FTMO"),
    ("EURUSDm", "EURUSD", "IC Markets"),
    ("BTCF26", "BTCUSD", "Futures"),
]

all_passed = True
for broker_symbol, expected_canonical, broker_name in test_cases:
    result = normalizer.to_canonical(broker_symbol)
    if result == expected_canonical:
        print(f"✅ {broker_symbol} -> {result} ({broker_name})")
    else:
        print(f"❌ {broker_symbol} -> {result} (expected {expected_canonical}, {broker_name})")
        all_passed = False

if all_passed:
    print("\n✅ All integration tests passed")
    sys.exit(0)
else:
    print("\n❌ Some integration tests failed")
    sys.exit(1)
