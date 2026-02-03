#!/usr/bin/env python
"""Verify existing tests still pass (no regressions)."""

import sys
import site
import os
import io
import contextlib

# Add user site-packages to path for --user installed packages
sys.path.append(site.USER_SITE)

# Add project root to path
sys.path.insert(0, '.')

# Now import pytest
try:
    import pytest
except ImportError:
    print("ERROR: pytest is not installed")
    print("\nPlease install pytest:")
    print("  pip install --user pytest")
    sys.exit(1)

def main():
    """Run existing tests excluding test_mt5_indicators.py."""
    import io
    import contextlib

    print("=" * 70)
    print("REGRESSION TEST VERIFICATION")
    print("=" * 70)
    print("Running: pytest tests/ -v --ignore=tests/test_mt5_indicators.py")
    print()

    # Capture pytest output
    output_buffer = io.StringIO()

    with contextlib.redirect_stdout(output_buffer):
        exit_code = pytest.main([
            'tests/',
            '-v',
            '--ignore=tests/test_mt5_indicators.py',
            '--ignore=tests/run_mt5_indicators_test.py',
            '--ignore=tests/check_deps.py',
            '--ignore=tests/check_indicator_coverage.py',
            '--ignore=tests/inspect_param_storage.py',
            '--tb=short',
            '-ra'
        ])

    # Get output
    output = output_buffer.getvalue()
    print(output)

    # Check for failures or errors
    failed_count = output.count("FAILED")
    error_count = output.count("ERROR")
    passed_count = output.count("PASSED")
    skipped_count = output.count("SKIPPED")

    print()
    print("=" * 70)
    print("REGRESSION TEST SUMMARY")
    print("=" * 70)
    print(f"PASSED:  {passed_count}")
    print(f"SKIPPED: {skipped_count}")
    print(f"FAILED:  {failed_count}")
    print(f"ERROR:   {error_count}")
    print("=" * 70)

    if failed_count > 0 or error_count > 0:
        print("\n❌ REGRESSION DETECTED: Some existing tests are failing!")
        return 1
    else:
        print("\n✅ NO REGRESSIONS: All existing tests still pass!")
        return 0

if __name__ == "__main__":
    sys.exit(main())
