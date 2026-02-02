#!/usr/bin/env python3
"""
Verify Symbol Normalization Configuration for All FTMO Categories

This script verifies that the symbol normalization system is correctly
configured for all 7 FTMO categories used in the discovery pipeline.

Categories:
1. crypto (1 symbol): BTCF26
2. commodities (3 symbols): XAUG26, XAUJ26, USOILH26
3. indices (3 symbols): US500H26, US100H26, US30H26
4. spot_fx_tier1 (16 symbols): EURUSD, AUDUSD, USDCAD, USDCHF, NZDUSD,
   AUDCAD, USDSEK, AUDCHF, CADCHF, EURAUD, EURCAD, EURCHF, EURNZD,
   EURSEK, NZDCAD, NZDCHF
5. spot_fx_tier2 (12 symbols): GBPAUD, GBPCAD, GBPJPY, GBPNZD, GBPUSD,
   GBPCHF, EURGBP, EURJPY, AUDJPY, CADJPY, CHFJPY, NZDJPY
6. spot_fx_tier3 (3 symbols): EURNOK, USDZAR, USDNOK
7. spot_fx_tier4 (1 symbol): USDMXN

Usage:
    python execution/verify_symbol_normalization.py
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Any

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from execution.symbol_config import (
        get_symbol_suffix,
        get_current_env_name,
        get_symbol,
        get_canonical_symbol,
        get_broker_symbol,
        _NORMALIZER_AVAILABLE
    )
    from DiscoveryEngine.bridge.symbol_normalizer import get_normalizer
except ImportError as e:
    print(f"ERROR: Failed to import required modules: {e}")
    sys.exit(1)


# FTMO Category Symbols (as per spec)
FTMO_CATEGORIES = {
    "crypto": ["BTCF26"],
    "commodities": ["XAUG26", "XAUJ26", "USOILH26"],
    "indices": ["US500H26", "US100H26", "US30H26"],
    "spot_fx_tier1": [
        "EURUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD",
        "AUDCAD", "USDSEK", "AUDCHF", "CADCHF", "EURAUD",
        "EURCAD", "EURCHF", "EURNZD", "EURSEK", "NZDCAD",
        "NZDCHF"
    ],
    "spot_fx_tier2": [
        "GBPAUD", "GBPCAD", "GBPJPY", "GBPNZD", "GBPUSD",
        "GBPCHF", "EURGBP", "EURJPY", "AUDJPY", "CADJPY",
        "CHFJPY", "NZDJPY"
    ],
    "spot_fx_tier3": ["EURNOK", "USDZAR", "USDNOK"],
    "spot_fx_tier4": ["USDMXN"]
}


def test_environment_config() -> Tuple[bool, str, Dict[str, Any]]:
    """Test 1: Verify environment configuration."""
    print("\n" + "="*70)
    print("TEST 1: Environment Configuration")
    print("="*70)

    env_name = get_current_env_name()
    suffix = get_symbol_suffix()

    print(f"Current Environment: {env_name}")
    print(f"Symbol Suffix: '{suffix}'")

    # Check if FTMO environment
    is_ftmo = env_name == "ftmo_vps"
    has_suffix = suffix == ".sim"

    passed = is_ftmo and has_suffix

    result = {
        "env_name": env_name,
        "suffix": suffix,
        "is_ftmo": is_ftmo,
        "has_suffix": has_suffix,
        "passed": passed
    }

    status = "✓ PASSED" if passed else "✗ FAILED"
    print(f"\nResult: {status}")
    if not passed:
        if not is_ftmo:
            print("  - Environment is not set to ftmo_vps")
        if not has_suffix:
            print("  - Symbol suffix is not '.sim'")

    return passed, "Environment Configuration", result


def test_normalizer_availability() -> Tuple[bool, str, Dict[str, Any]]:
    """Test 2: Verify symbol normalizer is available."""
    print("\n" + "="*70)
    print("TEST 2: Symbol Normalizer Availability")
    print("="*70)

    print(f"Normalizer Available: {_NORMALIZER_AVAILABLE}")

    if not _NORMALIZER_AVAILABLE:
        print("\nResult: ✗ FAILED")
        print("  - Symbol normalizer module not available")
        return False, "Normalizer Availability", {"passed": False}

    try:
        normalizer = get_normalizer()
        print(f"Normalizer Initialized: ✓")
        print(f"Config Path: {normalizer.config_path}")

        # Get supported brokers
        brokers = normalizer.get_supported_brokers()
        print(f"Supported Brokers: {', '.join(brokers)}")

        # Check FTMO broker
        ftmo_info = normalizer.get_broker_info("ftmo")
        if ftmo_info:
            print(f"\nFTMO Broker Info:")
            print(f"  - Name: {ftmo_info['name']}")
            print(f"  - Description: {ftmo_info['description']}")
            print(f"  - Suffix: {ftmo_info['suffix']}")
            print(f"  - Variant Count: {ftmo_info['variant_count']}")

        passed = "ftmo" in brokers and ftmo_info is not None
        result = {
            "normalizer_available": True,
            "supported_brokers": brokers,
            "ftmo_configured": "ftmo" in brokers,
            "ftmo_info": ftmo_info,
            "passed": passed
        }

        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"\nResult: {status}")
        if not passed:
            print("  - FTMO broker not configured in symbol mapping")

        return passed, "Normalizer Availability", result

    except Exception as e:
        print(f"\nResult: ✗ FAILED")
        print(f"  - Error: {e}")
        return False, "Normalizer Availability", {"passed": False, "error": str(e)}


def test_futures_mapping() -> Tuple[bool, str, Dict[str, Any]]:
    """Test 3: Verify futures contract mappings."""
    print("\n" + "="*70)
    print("TEST 3: Futures Contract Mapping")
    print("="*70)

    if not _NORMALIZER_AVAILABLE:
        print("\nResult: ✗ SKIPPED (normalizer not available)")
        return False, "Futures Mapping", {"skipped": True}

    normalizer = get_normalizer()

    # Test futures symbols
    futures_tests = {
        "BTCF26": "BTCUSD",
        "XAUG26": "XAUUSD",
        "XAUJ26": "XAUUSD",
        "USOILH26": "USOIL",
        "US500H26": "US500",
        "US100H26": "US100",
        "US30H26": "US30"
    }

    print("Testing futures contract to canonical mapping:")
    print("(This is the critical direction for FTMO discovery)")
    results = {}
    all_passed = True

    for futures_symbol, expected_canonical in futures_tests.items():
        canonical = normalizer.to_canonical(futures_symbol)
        passed = canonical == expected_canonical
        status = "✓" if passed else "✗"
        print(f"  {status} {futures_symbol:15} -> {canonical:15} (expected: {expected_canonical})")

        results[futures_symbol] = {
            "expected": expected_canonical,
            "actual": canonical,
            "passed": passed
        }
        if not passed:
            all_passed = False

    # Test reverse mapping (canonical to futures) - INFORMATIONAL ONLY
    print("\nTesting canonical to futures contract mapping:")
    print("(NOTE: Reverse mapping is informational only - not used in FTMO discovery)")
    print("FTMO uses specific contract codes (F26, G26, H26, J26) directly.")
    print("Multiple futures contracts map to the same canonical symbol.")
    for futures_symbol, expected_canonical in futures_tests.items():
        broker_sym = normalizer.to_broker(expected_canonical, broker_id="futures")
        # Don't fail the test for reverse mapping - it's informational
        status = "ℹ"  # Informational
        print(f"  {status} {expected_canonical:15} -> {broker_sym:15} (FTMO uses: {futures_symbol})")

        results[f"{expected_canonical}_to_futures"] = {
            "expected": futures_symbol,
            "actual": broker_sym,
            "informational": True
        }

    # Only count forward mapping in pass/fail
    status = "✓ PASSED" if all_passed else "✗ FAILED"
    print(f"\nResult: {status} (forward mapping critical, reverse mapping informational)")

    return all_passed, "Futures Mapping", {"tests": results, "passed": all_passed}


def test_spot_fx_mapping() -> Tuple[bool, str, Dict[str, Any]]:
    """Test 4: Verify spot FX mappings."""
    print("\n" + "="*70)
    print("TEST 4: Spot FX Symbol Mapping")
    print("="*70)

    if not _NORMALIZER_AVAILABLE:
        print("\nResult: ✗ SKIPPED (normalizer not available)")
        return False, "Spot FX Mapping", {"skipped": True}

    normalizer = get_normalizer()

    # Sample of spot FX symbols to test
    spot_fx_tests = [
        "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD",
        "AUDUSD", "NZDUSD", "EURGBP", "EURJPY", "GBPJPY",
        "AUDJPY", "CADJPY", "CHFJPY", "NZDJPY", "EURNOK",
        "USDZAR", "USDNOK", "USDMXN"
    ]

    print("Testing spot FX canonical to FTMO broker mapping:")
    results = {}
    all_passed = True

    for canonical in spot_fx_tests:
        broker_sym = normalizer.to_broker(canonical, broker_id="ftmo")
        expected = f"{canonical}.sim"
        passed = broker_sym == expected
        status = "✓" if passed else "✗"
        print(f"  {status} {canonical:15} -> {broker_sym:20} (expected: {expected})")

        results[canonical] = {
            "expected": expected,
            "actual": broker_sym,
            "passed": passed
        }
        if not passed:
            all_passed = False

    # Test reverse mapping (FTMO to canonical)
    print("\nTesting FTMO broker to canonical mapping:")
    for canonical in spot_fx_tests:
        broker_sym = f"{canonical}.sim"
        canonical_result = normalizer.to_canonical(broker_sym)
        passed = canonical_result == canonical
        status = "✓" if passed else "✗"
        print(f"  {status} {broker_sym:20} -> {canonical_result:15} (expected: {canonical})")

        results[f"{broker_sym}_to_canonical"] = {
            "expected": canonical,
            "actual": canonical_result,
            "passed": passed
        }
        if not passed:
            all_passed = False

    status = "✓ PASSED" if all_passed else "✗ FAILED"
    print(f"\nResult: {status}")

    return all_passed, "Spot FX Mapping", {"tests": results, "passed": all_passed}


def test_environment_suffix_application() -> Tuple[bool, str, Dict[str, Any]]:
    """Test 5: Verify environment suffix application."""
    print("\n" + "="*70)
    print("TEST 5: Environment Suffix Application")
    print("="*70)

    suffix = get_symbol_suffix()
    print(f"Current suffix: '{suffix}'")

    # Test symbols
    test_symbols = {
        "BTCF26": f"BTCF26{suffix}",
        "XAUG26": f"XAUG26{suffix}",
        "XAUJ26": f"XAUJ26{suffix}",
        "USOILH26": f"USOILH26{suffix}",
        "US500H26": f"US500H26{suffix}",
        "US100H26": f"US100H26{suffix}",
        "US30H26": f"US30H26{suffix}",
        "EURUSD": f"EURUSD{suffix}",
        "GBPUSD": f"GBPUSD{suffix}",
        "EURNOK": f"EURNOK{suffix}",
        "USDZAR": f"USDZAR{suffix}",
        "USDNOK": f"USDNOK{suffix}",
        "USDMXN": f"USDMXN{suffix}"
    }

    print("\nTesting environment suffix application:")
    results = {}
    all_passed = True

    for base_symbol, expected in test_symbols.items():
        actual = get_symbol(base_symbol)
        passed = actual == expected
        status = "✓" if passed else "✗"
        print(f"  {status} {base_symbol:15} -> {actual:20} (expected: {expected})")

        results[base_symbol] = {
            "expected": expected,
            "actual": actual,
            "passed": passed
        }
        if not passed:
            all_passed = False

    status = "✓ PASSED" if all_passed else "✗ FAILED"
    print(f"\nResult: {status}")

    return all_passed, "Environment Suffix Application", {
        "suffix": suffix,
        "tests": results,
        "passed": all_passed
    }


def test_category_coverage() -> Tuple[bool, str, Dict[str, Any]]:
    """Test 6: Verify all FTMO category symbols are covered."""
    print("\n" + "="*70)
    print("TEST 6: FTMO Category Coverage")
    print("="*70)

    if not _NORMALIZER_AVAILABLE:
        print("\nResult: ✗ SKIPPED (normalizer not available)")
        return False, "Category Coverage", {"skipped": True}

    normalizer = get_normalizer()
    suffix = get_symbol_suffix()

    category_results = {}
    all_passed = True

    for category, symbols in FTMO_CATEGORIES.items():
        print(f"\nCategory: {category} ({len(symbols)} symbols)")
        category_passed = True
        symbol_results = {}

        for symbol in symbols:
            # Apply environment suffix
            broker_symbol = get_symbol(symbol)

            # Convert to canonical
            canonical = get_canonical_symbol(broker_symbol)

            # For futures symbols, check if they map to correct canonical
            # For spot FX, check if they map correctly
            if symbol.endswith(("F26", "G26", "H26", "J26")):
                # Futures symbol - should map to different canonical
                passed = canonical != symbol  # Should be different (canonical name)
            else:
                # Spot FX - should map to itself or self with suffix removed
                passed = canonical == symbol or canonical == symbol.replace(suffix, "")

            status = "✓" if passed else "✗"
            print(f"  {status} {symbol:15} -> {broker_symbol:20} -> {canonical:15}")

            symbol_results[symbol] = {
                "broker_symbol": broker_symbol,
                "canonical": canonical,
                "passed": passed
            }
            if not passed:
                category_passed = False
                all_passed = False

        category_results[category] = {
            "total_symbols": len(symbols),
            "passed_symbols": sum(1 for r in symbol_results.values() if r["passed"]),
            "failed_symbols": sum(1 for r in symbol_results.values() if not r["passed"]),
            "symbols": symbol_results,
            "passed": category_passed
        }

    status = "✓ PASSED" if all_passed else "✗ FAILED"
    print(f"\nResult: {status}")

    return all_passed, "Category Coverage", {
        "categories": category_results,
        "passed": all_passed
    }


def main():
    """Run all verification tests."""
    print("\n" + "="*70)
    print("SYMBOL NORMALIZATION VERIFICATION FOR FTMO CATEGORIES")
    print("="*70)
    print(f"Environment: {get_current_env_name()}")
    print(f"Symbol Suffix: '{get_symbol_suffix()}'")

    # Run all tests
    tests = [
        test_environment_config,
        test_normalizer_availability,
        test_futures_mapping,
        test_spot_fx_mapping,
        test_environment_suffix_application,
        test_category_coverage
    ]

    results = []
    for test in tests:
        try:
            passed, name, result = test()
            results.append((name, passed, result))
        except Exception as e:
            print(f"\nERROR in {test.__name__}: {e}")
            results.append((test.__name__, False, {"error": str(e)}))

    # Print summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)

    total_tests = len(results)
    passed_tests = sum(1 for _, passed, _ in results if passed)

    for name, passed, _ in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"  {status}: {name}")

    print(f"\nTotal: {passed_tests}/{total_tests} tests passed")

    # Generate detailed results
    detailed_results = {
        "environment": get_current_env_name(),
        "suffix": get_symbol_suffix(),
        "tests": {
            name: {"passed": passed, **result}
            for name, passed, result in results
        },
        "summary": {
            "total": total_tests,
            "passed": passed_tests,
            "failed": total_tests - passed_tests
        }
    }

    # Save to file
    output_path = Path(".tmp") / "symbol_normalization_verification.json"
    output_path.parent.mkdir(exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(detailed_results, f, indent=2)

    print(f"\nDetailed results saved to: {output_path}")

    # Exit with appropriate code
    if passed_tests == total_tests:
        print("\n✓ All symbol normalization tests PASSED!")
        return 0
    else:
        print(f"\n✗ {total_tests - passed_tests} test(s) FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
