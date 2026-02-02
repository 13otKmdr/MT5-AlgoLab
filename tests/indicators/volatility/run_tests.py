#!/usr/bin/env python
"""
Simple test runner for volatility indicators when pytest is not available.
"""

import sys
import numpy as np
from numpy.testing import assert_allclose

# Add parent directory to path
sys.path.insert(0, '.')

from DiscoveryEngine.indicators.volatility.atr import ATR
from DiscoveryEngine.indicators.volatility.atr_kijun import ATRKijunSen
from DiscoveryEngine.indicators.volatility.keltner_channel import KeltnerChannel
from DiscoveryEngine.indicators.volatility.donchian_channel import DonchianChannel
from DiscoveryEngine.indicators.volatility.bollinger_bands import BollingerBands


def generate_sample_data(n=100):
    """Generate sample OHLCV data for testing."""
    np.random.seed(42)

    open_p = np.linspace(100, 110, n) + np.random.randn(n) * 0.5
    high = open_p + np.abs(np.random.randn(n)) * 1.0
    low = open_p - np.abs(np.random.randn(n)) * 1.0
    close = open_p + np.random.randn(n) * 0.5
    volume = np.random.randint(1000, 10000, n)

    return open_p, high, low, close, volume


def test_atr():
    """Test ATR indicator."""
    print("Testing ATR...")
    open_p, high, low, close, volume = generate_sample_data()

    indicator = ATR()
    assert indicator.name == "ATR"
    assert indicator.type == "volatility"

    result = indicator.calculate(open_p, high, low, close, volume, period=14)
    assert result.shape == close.shape
    assert np.sum(~np.isnan(result)) > 0

    # Check that non-NaN values are positive
    valid_values = result[~np.isnan(result)]
    assert np.all(valid_values >= 0)

    print("  ✓ ATR tests passed")


def test_atr_kijun():
    """Test ATR Kijun-Sen indicator."""
    print("Testing ATR Kijun-Sen...")
    open_p, high, low, close, volume = generate_sample_data()

    indicator = ATRKijunSen()
    assert indicator.name == "ATRKijunSen"
    assert indicator.type == "volatility"

    result = indicator.calculate(open_p, high, low, close, volume)
    assert result.shape == close.shape
    assert np.sum(~np.isnan(result)) > 0

    print("  ✓ ATR Kijun-Sen tests passed")


def test_keltner():
    """Test Keltner Channel indicator."""
    print("Testing Keltner Channel...")
    open_p, high, low, close, volume = generate_sample_data()

    indicator = KeltnerChannel()
    assert indicator.name == "KeltnerChannel"
    assert indicator.type == "volatility"

    result = indicator.calculate(open_p, high, low, close, volume)
    assert result.shape == close.shape
    assert np.sum(~np.isnan(result)) > 0

    print("  ✓ Keltner Channel tests passed")


def test_donchian():
    """Test Donchian Channel indicator."""
    print("Testing Donchian Channel...")
    open_p, high, low, close, volume = generate_sample_data()

    indicator = DonchianChannel()
    assert indicator.name == "DonchianChannel"
    assert indicator.type == "volatility"

    result = indicator.calculate(open_p, high, low, close, volume, period=20)
    assert result.shape == close.shape
    assert np.sum(~np.isnan(result)) > 0

    print("  ✓ Donchian Channel tests passed")


def test_bollinger():
    """Test Bollinger Bands indicator."""
    print("Testing Bollinger Bands...")
    open_p, high, low, close, volume = generate_sample_data()

    indicator = BollingerBands()
    assert indicator.name == "BollingerBands"
    assert indicator.type == "volatility"

    result = indicator.calculate(open_p, high, low, close, volume, period=20)
    assert result.shape == close.shape
    assert np.sum(~np.isnan(result)) > 0

    # Verify SMA calculation for one point
    idx = 50
    expected_sma = np.mean(close[idx - 19:idx + 1])
    assert_allclose(result[idx], expected_sma, rtol=1e-10)

    print("  ✓ Bollinger Bands tests passed")


def main():
    """Run all tests."""
    print("=" * 60)
    print("Running Volatility Indicators Tests")
    print("=" * 60)

    try:
        test_atr()
        test_atr_kijun()
        test_keltner()
        test_donchian()
        test_bollinger()

        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
        return 0

    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
