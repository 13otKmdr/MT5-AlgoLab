"""
Test runner script for MT5 Indicators tests.
Runs the test_mt5_indicators.py test suite and reports results.

Note: Coverage checking is disabled for this test file since it tests
external MQL5 indicators (not Python code coverage).
"""
import sys
import site
import os

# Add user site-packages to path for --user installed packages
sys.path.append(site.USER_SITE)

# Add project root to path
sys.path.insert(0, '.')

def main():
    # Now import pytest and run the tests
    try:
        import pytest

        print("=" * 70)
        print("Running MT5 Indicators Test Suite")
        print("=" * 70)
        print("Note: Coverage disabled for MT5 indicator tests")
        print("=" * 70)

        # Run pytest with verbose output and NO coverage checks
        exit_code = pytest.main([
            'tests/test_mt5_indicators.py',
            '-v',
            '--tb=short',
            '-ra',
            '--no-cov',  # Disable coverage for this test file
            '-p', 'no:cacheprovider'  # Disable cache to avoid issues
        ])

        print("\n" + "=" * 70)
        if exit_code == 0:
            print("✓ All tests passed!")
        else:
            print("✗ Some tests failed")
        print("=" * 70)

        sys.exit(exit_code)

    except ImportError as e:
        print(f"ERROR: pytest is not installed: {e}")
        print("\nPlease install pytest:")
        print("  pip install --user pytest")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
