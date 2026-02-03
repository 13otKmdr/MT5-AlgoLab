"""
Verification script for indicator test fixtures
Tests that fixtures can be imported and used without errors
"""
import sys
import os

# Add tests directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

def test_fixture_imports():
    """Test that fixture modules can be imported"""
    try:
        from tests.fixtures import indicator_data
        print("✓ tests.fixtures.indicator_data imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import tests.fixtures.indicator_data: {e}")
        return False

    try:
        from tests.helpers import indicator_test_helpers
        print("✓ tests.helpers.indicator_test_helpers imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import tests.helpers.indicator_test_helpers: {e}")
        return False

    return True


def test_fixture_functions_exist():
    """Test that required fixture functions exist"""
    from tests.fixtures import indicator_data

    required_fixtures = [
        'sample_ohlcv_data',
        'sample_ohlcv_data_20',
        'sample_ohlcv_data_50',
        'sample_ohlcv_trending_up',
        'sample_ohlcv_trending_down',
        'sample_ohlcv_sideways',
        'sample_ohlcv_volatile',
        'sample_ohlcv_with_nan',
        'sample_ohlcv_empty',
        'sample_ohlcv_single_value',
        'sample_close_prices',
        'sample_close_prices_20',
        'sample_close_prices_trending',
        'sample_close_prices_volatile',
    ]

    missing = []
    for fixture_name in required_fixtures:
        if not hasattr(indicator_data, fixture_name):
            missing.append(fixture_name)

    if missing:
        print(f"✗ Missing fixtures: {', '.join(missing)}")
        return False

    print(f"✓ All {len(required_fixtures)} required fixtures exist")
    return True


def test_helper_functions_exist():
    """Test that required helper functions exist"""
    from tests.helpers import indicator_test_helpers

    required_helpers = [
        'assert_shape_match',
        'assert_warmup_period',
        'assert_valid_values',
        'assert_value_range',
        'assert_no_nan_propagation',
        'assert_recurrence_relation',
        'assert_indicator_output',
        'verify_indicator_output',
    ]

    missing = []
    for helper_name in required_helpers:
        if not hasattr(indicator_test_helpers, helper_name):
            missing.append(helper_name)

    if missing:
        print(f"✗ Missing helper functions: {', '.join(missing)}")
        return False

    print(f"✓ All {len(required_helpers)} required helper functions exist")
    return True


def main():
    """Run all verification tests"""
    print("=" * 60)
    print("Fixture and Helper Verification")
    print("=" * 60)

    results = []

    # Test imports
    print("\n1. Testing imports...")
    results.append(test_fixture_imports())

    # Test fixture functions
    print("\n2. Testing fixture functions...")
    results.append(test_fixture_functions_exist())

    # Test helper functions
    print("\n3. Testing helper functions...")
    results.append(test_helper_functions_exist())

    # Summary
    print("\n" + "=" * 60)
    if all(results):
        print("✓ ALL TESTS PASSED")
        print("=" * 60)
        return 0
    else:
        print("✗ SOME TESTS FAILED")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
