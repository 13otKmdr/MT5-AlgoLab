"""
Unit tests for volatility indicators in IndicatorLibrary
Tests volatility indicators: ATR, Keltner Channel, Donchian Channel, Bollinger Bands, ATR Kijun-Sen
"""

import pytest
import numpy as np
import pandas as pd
from numpy.testing import assert_allclose

from DiscoveryEngine.indicators.volatility.atr import ATR
from DiscoveryEngine.indicators.volatility.atr_kijun import ATRKijunSen
from DiscoveryEngine.indicators.volatility.keltner_channel import KeltnerChannel
from DiscoveryEngine.indicators.volatility.donchian_channel import DonchianChannel
from DiscoveryEngine.indicators.volatility.bollinger_bands import BollingerBands


# ============================================================================
# ATR TESTS
# ============================================================================

def test_atr_vectorized():
    """Verify ATR runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    high = np.array([1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5])
    low = np.array([0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5])
    volume = np.array([100, 110, 120, 130, 140, 150, 160, 170, 180, 190])

    indicator = ATR()
    result = indicator.calculate(open_p, high, low, prices, volume, period=5)

    # Check shape
    assert len(result) == len(prices)

    # First few values should be NaN
    assert np.isnan(result[0])
    assert np.isnan(result[4])

    # Value at index 5 should be valid
    assert not np.isnan(result[5])
    assert not np.isnan(result[-1])

    # ATR should be positive
    assert result[5] > 0


def test_atr_accuracy():
    """Verify ATR calculation matches True Range formula."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    open_p = close.copy()
    high = np.array([10.5, 11.5, 12.5, 13.5, 14.5, 15.5, 16.5, 17.5, 18.5, 19.5])
    low = np.array([9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 15.5, 16.5, 17.5, 18.5])
    volume = np.array([100] * 10)

    period = 3

    indicator = ATR()
    result = indicator.calculate(open_p, high, low, close, volume, period=period)

    # Manually calculate first True Range values
    # TR[i] = max(high[i], close[i-1]) - min(low[i], close[i-1])
    tr_1 = max(high[1], close[0]) - min(low[1], close[0])  # 11.5 - 10 = 1.5
    tr_2 = max(high[2], close[1]) - min(low[2], close[1])  # 12.5 - 11 = 1.5
    tr_3 = max(high[3], close[2]) - min(low[3], close[2])  # 13.5 - 12 = 1.5

    # First ATR is average of first 'period' TR values
    expected_first_atr = (tr_1 + tr_2 + tr_3) / 3.0

    assert np.isclose(result[period], expected_first_atr, atol=1e-10)


def test_atr_empty_input():
    """Verify ATR handles empty input gracefully."""
    prices = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = ATR()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return empty array
    assert len(result) == 0


def test_atr_insufficient_data():
    """Verify ATR handles insufficient data gracefully."""
    prices = np.array([1.0, 2.0, 3.0])  # Less than period
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100, 110, 120])

    indicator = ATR()
    result = indicator.calculate(open_p, high, low, prices, volume, period=14)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_atr_positive_values():
    """Verify ATR always returns positive or zero values."""
    np.random.seed(42)
    n = 50
    prices = 100 + np.random.randn(n) * 5
    open_p = prices.copy()
    high = prices + np.abs(np.random.randn(n)) * 2
    low = prices - np.abs(np.random.randn(n)) * 2
    volume = np.random.randint(1000, 10000, n)

    indicator = ATR()
    result = indicator.calculate(open_p, high, low, prices, volume, period=14)

    # Check that non-NaN values are positive
    valid_values = result[~np.isnan(result)]
    assert np.all(valid_values >= 0)


def test_atr_custom_period():
    """Verify ATR works with different periods."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 16)

    indicator = ATR()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, prices, volume, period=5)
    assert len(result_5) == len(prices)
    assert not np.isnan(result_5[5])
    assert not np.isnan(result_5[-1])

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, prices, volume, period=10)
    assert len(result_10) == len(prices)
    assert not np.isnan(result_10[10])
    assert not np.isnan(result_10[-1])


def test_atr_properties():
    """Verify ATR indicator properties."""
    indicator = ATR()

    assert indicator.name == "ATR"
    assert indicator.type == "volatility"


def test_atr_nan_handling():
    """Verify ATR handles NaN in input gracefully."""
    prices = np.array([10.0, 11.0, np.nan, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = ATR()
    result = indicator.calculate(open_p, high, low, prices, volume, period=5)

    # Should return same shape
    assert len(result) == len(prices)

    # Should handle NaN without crashing
    # Result may contain NaN but that's expected


# ============================================================================
# BOLLINGER BANDS TESTS
# ============================================================================

def test_bollinger_bands_vectorized():
    """Verify Bollinger Bands runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 16)

    indicator = BollingerBands()
    result = indicator.calculate(open_p, high, low, prices, volume, period=5)

    # Check shape
    assert len(result) == len(prices)

    # First values should be NaN
    assert np.isnan(result[0])
    assert np.isnan(result[3])

    # Value at index 4 should be valid
    assert not np.isnan(result[4])
    assert not np.isnan(result[-1])

    # Result should be in range of prices
    assert 10.0 <= result[-1] <= 25.0


def test_bollinger_bands_sma_calculation():
    """Verify Bollinger Bands middle line is SMA."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    period = 5
    indicator = BollingerBands()
    result = indicator.calculate(open_p, high, low, prices, volume, period=period)

    # Manually calculate SMA for index 10 (last value)
    expected_sma = np.mean(prices[6:11])  # Last 5 values

    assert_allclose(result[10], expected_sma, rtol=1e-10)


def test_bollinger_bands_empty_input():
    """Verify Bollinger Bands handles empty input gracefully."""
    prices = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = BollingerBands()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return empty array
    assert len(result) == 0


def test_bollinger_bands_insufficient_data():
    """Verify Bollinger Bands handles insufficient data gracefully."""
    prices = np.array([10.0, 11.0, 12.0])  # Less than period
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100, 110, 120])

    indicator = BollingerBands()
    result = indicator.calculate(open_p, high, low, prices, volume, period=20)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_bollinger_bands_custom_period():
    """Verify Bollinger Bands works with different periods."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = BollingerBands()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, prices, volume, period=5)
    assert len(result_5) == len(prices)
    assert not np.isnan(result_5[4])

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, prices, volume, period=10)
    assert len(result_10) == len(prices)
    assert not np.isnan(result_10[9])


def test_bollinger_bands_deviation_parameter():
    """Verify Bollinger Bands deviation parameter is accepted."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 16)

    indicator = BollingerBands()

    # Test with different deviation values
    result_1 = indicator.calculate(open_p, high, low, prices, volume, period=5, deviation=1.0)
    result_2 = indicator.calculate(open_p, high, low, prices, volume, period=5, deviation=2.0)
    result_3 = indicator.calculate(open_p, high, low, prices, volume, period=5, deviation=3.0)

    # All should return valid results
    assert len(result_1) == len(prices)
    assert len(result_2) == len(prices)
    assert len(result_3) == len(prices)

    assert not np.isnan(result_1[-1])
    assert not np.isnan(result_2[-1])
    assert not np.isnan(result_3[-1])


def test_bollinger_bands_properties():
    """Verify Bollinger Bands indicator properties."""
    indicator = BollingerBands()

    assert indicator.name == "BollingerBands"
    assert indicator.type == "volatility"


def test_bollinger_bands_nan_handling():
    """Verify Bollinger Bands handles NaN in input gracefully."""
    prices = np.array([10.0, 11.0, np.nan, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = BollingerBands()
    result = indicator.calculate(open_p, high, low, prices, volume, period=5)

    # Should return same shape
    assert len(result) == len(prices)


# ============================================================================
# KELTNER CHANNEL TESTS
# ============================================================================

def test_keltner_channel_vectorized():
    """Verify Keltner Channel runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 16)

    indicator = KeltnerChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, ema_period=5)

    # Check shape
    assert len(result) == len(prices)

    # First values should be NaN
    assert np.isnan(result[0])
    assert np.isnan(result[3])

    # Value at index 4 should be valid
    assert not np.isnan(result[4])
    assert not np.isnan(result[-1])

    # Result should be in range of prices
    assert 10.0 <= result[-1] <= 25.0


def test_keltner_channel_ema_calculation():
    """Verify Keltner Channel middle line is EMA."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    ema_period = 5
    indicator = KeltnerChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, ema_period=ema_period)

    # Calculate EMA manually for verification
    alpha = 2.0 / (ema_period + 1)
    ema_manual = np.full_like(prices, np.nan, dtype=np.float64)
    ema_manual[ema_period - 1] = np.mean(prices[:ema_period])

    for i in range(ema_period, len(prices)):
        ema_manual[i] = alpha * prices[i] + (1 - alpha) * ema_manual[i - 1]

    assert_allclose(result[-1], ema_manual[-1], rtol=1e-10)


def test_keltner_channel_empty_input():
    """Verify Keltner Channel handles empty input gracefully."""
    prices = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = KeltnerChannel()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return empty array
    assert len(result) == 0


def test_keltner_channel_insufficient_data():
    """Verify Keltner Channel handles insufficient data gracefully."""
    prices = np.array([10.0, 11.0, 12.0])  # Less than EMA period
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100, 110, 120])

    indicator = KeltnerChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, ema_period=20)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_keltner_channel_custom_periods():
    """Verify Keltner Channel works with different periods."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = KeltnerChannel()

    # Test with different EMA periods
    result_5 = indicator.calculate(open_p, high, low, prices, volume, ema_period=5)
    assert len(result_5) == len(prices)
    assert not np.isnan(result_5[-1])

    result_10 = indicator.calculate(open_p, high, low, prices, volume, ema_period=10)
    assert len(result_10) == len(prices)
    assert not np.isnan(result_10[-1])


def test_keltner_channel_multiplier_parameter():
    """Verify Keltner Channel multiplier parameter is accepted."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = KeltnerChannel()

    # Test with different multiplier values
    result_1 = indicator.calculate(open_p, high, low, prices, volume, ema_period=5, multiplier=1.0)
    result_2 = indicator.calculate(open_p, high, low, prices, volume, ema_period=5, multiplier=2.0)
    result_3 = indicator.calculate(open_p, high, low, prices, volume, ema_period=5, multiplier=3.0)

    # All should return valid results (middle line doesn't change with multiplier)
    assert len(result_1) == len(prices)
    assert len(result_2) == len(prices)
    assert len(result_3) == len(prices)


def test_keltner_channel_properties():
    """Verify Keltner Channel indicator properties."""
    indicator = KeltnerChannel()

    assert indicator.name == "KeltnerChannel"
    assert indicator.type == "volatility"


def test_keltner_channel_nan_handling():
    """Verify Keltner Channel handles NaN in input gracefully."""
    prices = np.array([10.0, 11.0, np.nan, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = KeltnerChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, ema_period=5)

    # Should return same shape
    assert len(result) == len(prices)


# ============================================================================
# DONCHIAN CHANNEL TESTS
# ============================================================================

def test_donchian_channel_vectorized():
    """Verify Donchian Channel runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 16)

    indicator = DonchianChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, period=5)

    # Check shape
    assert len(result) == len(prices)

    # First values should be NaN
    assert np.isnan(result[0])
    assert np.isnan(result[3])

    # Value at index 4 should be valid
    assert not np.isnan(result[4])
    assert not np.isnan(result[-1])

    # Result should be in range of prices
    assert 10.0 <= result[-1] <= 25.0


def test_donchian_channel_middle_calculation():
    """Verify Donchian Channel middle line is average of upper and lower."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 10)

    period = 5
    indicator = DonchianChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, period=period)

    # Manually calculate upper, lower, and middle for index 9
    upper = np.max(high[5:10])
    lower = np.min(low[5:10])
    expected_middle = (upper + lower) / 2.0

    assert_allclose(result[9], expected_middle, rtol=1e-10)


def test_donchian_channel_empty_input():
    """Verify Donchian Channel handles empty input gracefully."""
    prices = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = DonchianChannel()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return empty array
    assert len(result) == 0


def test_donchian_channel_insufficient_data():
    """Verify Donchian Channel handles insufficient data gracefully."""
    prices = np.array([10.0, 11.0, 12.0])  # Less than period
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100, 110, 120])

    indicator = DonchianChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, period=20)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_donchian_channel_custom_period():
    """Verify Donchian Channel works with different periods."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = DonchianChannel()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, prices, volume, period=5)
    assert len(result_5) == len(prices)
    assert not np.isnan(result_5[4])

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, prices, volume, period=10)
    assert len(result_10) == len(prices)
    assert not np.isnan(result_10[9])


def test_donchian_channel_within_bounds():
    """Verify Donchian Channel middle line is within high/low bounds."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    period = 5
    indicator = DonchianChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, period=period)

    # For valid indices, check that result is between low and high (with tolerance)
    for i in range(period, len(result)):
        if not np.isnan(result[i]):
            # Result should be between low and high (roughly)
            # The channel uses max high over period and min low over period
            # So the middle can be outside the *current* bar's low/high, but should be bounded
            # by the lookback window's low/high.
            min_low = np.min(low[i - period + 1:i + 1])
            max_high = np.max(high[i - period + 1:i + 1])
            assert result[i] >= min_low
            assert result[i] <= max_high


def test_donchian_channel_properties():
    """Verify Donchian Channel indicator properties."""
    indicator = DonchianChannel()

    assert indicator.name == "DonchianChannel"
    assert indicator.type == "volatility"


def test_donchian_channel_nan_handling():
    """Verify Donchian Channel handles NaN in input gracefully."""
    prices = np.array([10.0, 11.0, np.nan, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = DonchianChannel()
    result = indicator.calculate(open_p, high, low, prices, volume, period=5)

    # Should return same shape
    assert len(result) == len(prices)


# ============================================================================
# ATR KIJUN-SEN TESTS
# ============================================================================

def test_atr_kijun_sen_vectorized():
    """Verify ATR Kijun-Sen runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 20)

    indicator = ATRKijunSen()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Check shape
    assert len(result) == len(prices)

    # Should have valid values
    assert not np.isnan(result[-1])


def test_atr_kijun_sen_empty_input():
    """Verify ATR Kijun-Sen handles empty input gracefully."""
    prices = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = ATRKijunSen()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return empty array
    assert len(result) == 0


def test_atr_kijun_sen_insufficient_data():
    """Verify ATR Kijun-Sen handles insufficient data gracefully."""
    prices = np.array([10.0, 11.0, 12.0])  # Less than required
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100, 110, 120])

    indicator = ATRKijunSen()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return close prices for insufficient data
    assert len(result) == len(prices)


def test_atr_kijun_sen_custom_parameters():
    """Verify ATR Kijun-Sen works with different parameters."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 16)

    indicator = ATRKijunSen()

    # Test with different parameters
    result_1 = indicator.calculate(open_p, high, low, prices, volume, atr_period=3, hhv_period=5, multiplier=2.0)
    assert len(result_1) == len(prices)
    assert not np.isnan(result_1[-1])

    result_2 = indicator.calculate(open_p, high, low, prices, volume, atr_period=5, hhv_period=10, multiplier=2.5)
    assert len(result_2) == len(prices)
    assert not np.isnan(result_2[-1])


def test_atr_kijun_sen_properties():
    """Verify ATR Kijun-Sen indicator properties."""
    indicator = ATRKijunSen()

    assert indicator.name == "ATRKijunSen"
    assert indicator.type == "volatility"


def test_atr_kijun_sen_nan_handling():
    """Verify ATR Kijun-Sen handles NaN in input gracefully."""
    prices = np.array([10.0, 11.0, np.nan, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 11)

    indicator = ATRKijunSen()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return same shape
    assert len(result) == len(prices)


def test_atr_kijun_sen_update_condition():
    """Verify ATR Kijun-Sen update condition logic."""
    # Create trending price data
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 16)

    indicator = ATRKijunSen()
    result = indicator.calculate(open_p, high, low, prices, volume, atr_period=3, hhv_period=5, multiplier=2.0)

    # Should have valid results
    assert len(result) == len(prices)
    assert not np.isnan(result[-1])

    # In trending market, values should be monotonically increasing or holding
    # (result[i] should be >= result[i-1] when close > highest_modified_high)
