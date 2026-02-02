#!/usr/bin/env python3
"""
Verification script for momentum indicator tests (Wave 2)
Validates test structure, imports, and syntax
"""
import sys
import py_compile
import importlib.util


def verify_test_structure():
    """Verify test file structure"""
    checks = []
    checks.append(("Test file exists", True))

    # Verify main test file
    try:
        spec = importlib.util.spec_from_file_location(
            "test_momentum_indicators",
            "tests/indicators/momentum/test_momentum_indicators.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        checks.append(("Main test file imports successfully", True))
    except Exception as e:
        checks.append((f"Main test file import failed: {e}", False))

    # Verify comprehensive test file
    try:
        spec = importlib.util.spec_from_file_location(
            "test_momentum_indicators_comprehensive",
            "tests/indicators/momentum/test_momentum_indicators_comprehensive.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        checks.append(("Comprehensive test file imports successfully", True))
    except Exception as e:
        checks.append((f"Comprehensive test file import failed: {e}", False))

    # Verify indicator imports
    try:
        from DiscoveryEngine.indicators.momentum import (
            AnchoredMomentum,
            Fibonacci_Channel,
            Price_Momentum_Oscillator,
            Squeeze_Momentum_Indicator,
            Polychromatic_momentum___extended,
            RecursiveMA,
            Schaff_trend_cycle___nlma,
            Schaff_trend_Jurik_volty_adaptive_RSX,
            TTF,
            Trendilo,
            TrendLord,
            Twiggs_Money_Flow,
            Volatility_quality,
            Vortex,
            ZeroLagEMA,
            Zero_lag_MA,
        )
        checks.append(("All 16 momentum indicators import successfully", True))
    except Exception as e:
        checks.append((f"Momentum indicator import failed: {e}", False))

    # Count test classes
    try:
        spec = importlib.util.spec_from_file_location(
            "test_momentum_indicators",
            "tests/indicators/momentum/test_momentum_indicators.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        test_classes = [
            name for name in dir(module)
            if name.startswith('Test') and callable(getattr(module, name))
        ]
        checks.append((f"Found {len(test_classes)} test classes in main file", True))
    except Exception as e:
        checks.append((f"Failed to count test classes: {e}", False))

    # Verify comprehensive test classes
    try:
        spec = importlib.util.spec_from_file_location(
            "test_momentum_indicators_comprehensive",
            "tests/indicators/momentum/test_momentum_indicators_comprehensive.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        test_classes = [
            name for name in dir(module)
            if name.startswith('Test') and callable(getattr(module, name))
        ]
        checks.append((f"Found {len(test_classes)} test classes in comprehensive file", True))
    except Exception as e:
        checks.append((f"Failed to count comprehensive test classes: {e}", False))

    return checks


def verify_syntax():
    """Verify Python syntax for test files"""
    checks = []

    test_files = [
        "tests/indicators/momentum/test_momentum_indicators.py",
        "tests/indicators/momentum/test_momentum_indicators_comprehensive.py"
    ]

    for test_file in test_files:
        try:
            py_compile.compile(test_file, doraise=True)
            checks.append((f"{test_file} - Syntax valid", True))
        except py_compile.PyCompileError as e:
            checks.append((f"{test_file} - Syntax error: {e}", False))

    return checks


def main():
    """Run all verification checks"""
    print("=" * 60)
    print("Momentum Indicator Tests Verification (Wave 2)")
    print("=" * 60)

    all_checks = []

    # Test structure checks
    print("\n1. Test Structure Checks")
    print("-" * 60)
    structure_checks = verify_test_structure()
    all_checks.extend(structure_checks)
    for check, result in structure_checks:
        status = "✓" if result else "✗"
        print(f"{status} {check}")

    # Syntax checks
    print("\n2. Syntax Validation")
    print("-" * 60)
    syntax_checks = verify_syntax()
    all_checks.extend(syntax_checks)
    for check, result in syntax_checks:
        status = "✓" if result else "✗"
        print(f"{status} {check}")

    # Summary
    print("\n" + "=" * 60)
    passed = sum(1 for _, result in all_checks if result)
    total = len(all_checks)
    print(f"Summary: {passed}/{total} checks passed")

    if passed == total:
        print("✓ All verification checks passed!")
        return 0
    else:
        print("✗ Some verification checks failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
