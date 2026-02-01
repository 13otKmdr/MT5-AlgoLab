"""
Test runner for momentum indicators - runs without pytest
"""
import sys
import os
import site

# Add user site-packages to path (for --user pip installs)
user_site = site.getusersitepackages()
if user_site not in sys.path:
    sys.path.append(user_site)

# Ensure execution module is importable
sys.path.append(os.getcwd())

# Import all test functions
from tests.test_indicators_momentum import (
    test_impulse_macd,
    test_trix,
    test_rsi,
    test_stochastic,
    test_williams_r,
    test_cci,
    test_mfi,
    test_roc,
    test_momentum,
    test_qqe,
    test_ppo,
    test_ultimate_oscillator
)

def run_test_function(test_func, test_name):
    """Run a single test function"""
    try:
        test_func()
        return True, None
    except AssertionError as e:
        return False, str(e)
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"

def main():
    """Run all momentum indicator tests"""
    print("\n" + "="*60)
    print("MOMENTUM INDICATORS TEST SUITE")
    print("="*60)

    tests = [
        (test_impulse_macd, "test_impulse_macd"),
        (test_trix, "test_trix"),
        (test_rsi, "test_rsi"),
        (test_stochastic, "test_stochastic"),
        (test_williams_r, "test_williams_r"),
        (test_cci, "test_cci"),
        (test_mfi, "test_mfi"),
        (test_roc, "test_roc"),
        (test_momentum, "test_momentum"),
        (test_qqe, "test_qqe"),
        (test_ppo, "test_ppo"),
        (test_ultimate_oscillator, "test_ultimate_oscillator"),
    ]

    passed = 0
    failed = 0
    errors = []

    for test_func, test_name in tests:
        success, error = run_test_function(test_func, test_name)
        if success:
            passed += 1
            print(f"  ✓ {test_name}")
        else:
            failed += 1
            errors.append((test_name, error))
            print(f"  ✗ {test_name}: {error}")

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"Total tests run: {passed + failed}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    if errors:
        print("\nFailed tests details:")
        for test_name, msg in errors:
            print(f"  - {test_name}: {msg}")

    # Expected 12 tests (one per indicator)
    expected = 12
    actual = passed + failed
    if actual == expected and failed == 0:
        print(f"\n✓ All {expected} tests passed!")
        return 0
    else:
        print(f"\n✗ Expected {expected} tests, got {actual}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
