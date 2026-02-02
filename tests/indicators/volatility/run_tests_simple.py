"""
Simple test runner for volatility indicators tests.
This script runs the tests directly without requiring pytest.
"""

import sys
import numpy as np

# Add the project root to the path
sys.path.insert(0, '.')

# Import all test functions
from tests.indicators.volatility.test_volatility_indicators import *

def run_tests():
    """Run all volatility indicator tests."""
    test_functions = [
        # ATR Tests
        test_atr_vectorized,
        test_atr_accuracy,
        test_atr_empty_input,
        test_atr_insufficient_data,
        test_atr_positive_values,
        test_atr_custom_period,
        test_atr_properties,
        test_atr_nan_handling,

        # Bollinger Bands Tests
        test_bollinger_bands_vectorized,
        test_bollinger_bands_sma_calculation,
        test_bollinger_bands_empty_input,
        test_bollinger_bands_insufficient_data,
        test_bollinger_bands_custom_period,
        test_bollinger_bands_deviation_parameter,
        test_bollinger_bands_properties,
        test_bollinger_bands_nan_handling,

        # Keltner Channel Tests
        test_keltner_channel_vectorized,
        test_keltner_channel_ema_calculation,
        test_keltner_channel_empty_input,
        test_keltner_channel_insufficient_data,
        test_keltner_channel_custom_periods,
        test_keltner_channel_multiplier_parameter,
        test_keltner_channel_properties,
        test_keltner_channel_nan_handling,

        # Donchian Channel Tests
        test_donchian_channel_vectorized,
        test_donchian_channel_middle_calculation,
        test_donchian_channel_empty_input,
        test_donchian_channel_insufficient_data,
        test_donchian_channel_custom_period,
        test_donchian_channel_within_bounds,
        test_donchian_channel_properties,
        test_donchian_channel_nan_handling,

        # ATR Kijun-Sen Tests
        test_atr_kijun_sen_vectorized,
        test_atr_kijun_sen_empty_input,
        test_atr_kijun_sen_insufficient_data,
        test_atr_kijun_sen_custom_parameters,
        test_atr_kijun_sen_properties,
        test_atr_kijun_sen_nan_handling,
        test_atr_kijun_sen_update_condition,
    ]

    passed = 0
    failed = 0
    errors = []

    for test_func in test_functions:
        try:
            test_func()
            passed += 1
            print(f"✓ {test_func.__name__}")
        except AssertionError as e:
            failed += 1
            errors.append((test_func.__name__, str(e)))
            print(f"✗ {test_func.__name__}: {e}")
        except Exception as e:
            failed += 1
            errors.append((test_func.__name__, str(e)))
            print(f"✗ {test_func.__name__}: ERROR - {e}")

    print(f"\n{'='*60}")
    print(f"Test Results: {passed} passed, {failed} failed out of {passed + failed} total")
    print(f"{'='*60}")

    if errors:
        print("\nFailed tests:")
        for name, error in errors:
            print(f"  - {name}: {error}")

    return failed == 0


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
