"""
Unit tests for trend indicators in IndicatorLibrary
Tests all 12 trend indicators: ALMA, JMA, TEMA, DEMA, KAMA, HULL MA, ZLEMA, T3, VWMA, SMMA, EMA, SMA
"""

import numpy as np
import pandas as pd
import pytest
from DiscoveryEngine.indicators.library import IndicatorLibrary


def test_alma_vectorized():
    """Verify ALMA runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5

    alma = IndicatorLibrary.alma(prices, period)

    # Check shape
    assert len(alma) == len(prices)

    # ALMA initializes with zeros, then computes from period-1
    assert alma[0] == 0.0
    assert alma[3] == 0.0
    assert alma[4] > 0.0  # First valid value

    # Check last value is valid
    assert not np.isnan(alma[-1])
    assert 8.0 < alma[-1] < 10.0


def test_alma_accuracy():
    """Verify ALMA calculation matches weighted sum formula."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 4
    offset = 0.85
    sigma = 6

    alma = IndicatorLibrary.alma(prices, period, offset, sigma)

    # Manual calculation for first valid point (index 3)
    # Calculate weights
    m = offset * (period - 1)
    s = period / sigma
    weights = np.zeros(period)
    for i in range(period):
        weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
    weights /= weights.sum()

    # Manual calculation
    expected = np.dot(prices[:period], weights)

    assert np.isclose(alma[3], expected, atol=1e-10)


def test_jma_vectorized():
    """Verify JMA runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5

    jma = IndicatorLibrary.jma(prices, period)

    # Check shape
    assert len(jma) == len(prices)

    # JMA initializes from first value, so no NaNs
    assert not np.isnan(jma[0])
    assert not np.isnan(jma[-1])

    # JMA should be close to prices but smoothed
    assert jma[-1] > 5.0


def test_jma_accuracy():
    """Verify JMA EMA-like calculation."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0])
    period = 3
    phase = 0

    jma = IndicatorLibrary.jma(prices, period, phase)

    # Manual calculation
    alpha = 2 / (period + 1)
    expected = np.zeros_like(prices)
    expected[0] = prices[0]
    for i in range(1, len(prices)):
        expected[i] = alpha * prices[i] + (1 - alpha) * expected[i - 1]

    np.testing.assert_array_almost_equal(jma, expected, decimal=10)


def test_alma_optimization_preserves_accuracy():
    """Verify optimized ALMA (vectorized) produces identical results to original loop implementation."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5
    offset = 0.85
    sigma = 6

    # Get optimized result
    alma_optimized = IndicatorLibrary.alma(prices, period, offset, sigma)

    # Original loop-based implementation (for comparison)
    m = offset * (period - 1)
    s = period / sigma
    alma_original = np.zeros_like(prices, dtype=np.float64)
    weights = np.zeros(period)

    for i in range(period):
        weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
    weights /= weights.sum()

    for i in range(period - 1, len(prices)):
        alma_original[i] = np.dot(prices[i - period + 1:i + 1], weights)

    # Verify optimized produces identical results to original
    np.testing.assert_array_almost_equal(alma_optimized, alma_original, decimal=10)


def test_jma_optimization_preserves_accuracy():
    """Verify optimized JMA (ewm-based) produces identical results to original loop implementation."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5
    phase = 0

    # Get optimized result
    jma_optimized = IndicatorLibrary.jma(prices, period, phase)

    # Original loop-based implementation (for comparison)
    alpha = 2 / (period + 1)
    jma_original = np.zeros_like(prices, dtype=np.float64)
    jma_original[0] = prices[0]
    for i in range(1, len(prices)):
        jma_original[i] = alpha * prices[i] + (1 - alpha) * jma_original[i - 1]

    # Verify optimized produces identical results to original
    np.testing.assert_array_almost_equal(jma_optimized, jma_original, decimal=10)


def test_tema_vectorized():
    """Verify TEMA runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5

    tema = IndicatorLibrary.tema(prices, period)

    # Check shape
    assert len(tema) == len(prices)

    # EWM starts from first value
    assert not np.isnan(tema[0])
    assert not np.isnan(tema[-1])

    # TEMA should react faster than simple EMA
    assert tema[-1] > 7.0


def test_tema_accuracy():
    """Verify TEMA formula: 3*EMA1 - 3*EMA2 + EMA3."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    period = 3

    tema = IndicatorLibrary.tema(prices, period)

    # Manual calculation
    ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
    ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
    ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
    expected = 3 * ema1 - 3 * ema2 + ema3

    np.testing.assert_array_almost_equal(tema, expected, decimal=10)


def test_dema_vectorized():
    """Verify DEMA runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5

    dema = IndicatorLibrary.dema(prices, period)

    # Check shape
    assert len(dema) == len(prices)

    # EWM starts from first value
    assert not np.isnan(dema[0])
    assert not np.isnan(dema[-1])

    # DEMA should react faster than simple EMA
    assert dema[-1] > 7.0


def test_dema_accuracy():
    """Verify DEMA formula: 2*EMA1 - EMA2."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    period = 3

    dema = IndicatorLibrary.dema(prices, period)

    # Manual calculation
    ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
    ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
    expected = 2 * ema1 - ema2

    np.testing.assert_array_almost_equal(dema, expected, decimal=10)


def test_kama_vectorized():
    """Verify KAMA runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0])
    period = 5

    kama = IndicatorLibrary.kama(prices, period)

    # Check shape
    assert len(kama) == len(prices)

    # KAMA initializes from first price
    assert not np.isnan(kama[0])
    assert not np.isnan(kama[-1])

    # KAMA should be in range of prices
    assert 10.0 < kama[-1] < 15.0


def test_kama_adaptive():
    """Verify KAMA adapts to trend (fast in trending, slow in ranging)."""
    # Strong uptrend
    trend_prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])

    # Ranging market
    range_prices = np.array([12.0, 11.0, 13.0, 12.0, 11.0, 13.0, 12.0, 11.0, 13.0, 12.0])

    kama_trend = IndicatorLibrary.kama(trend_prices, period=5)
    kama_range = IndicatorLibrary.kama(range_prices, period=5)

    # KAMA should follow trend more closely in trending market
    # Check last values
    assert kama_trend[-1] > 15.0  # Should follow uptrend
    assert 11.0 < kama_range[-1] < 13.0  # Should stay in range


def test_hull_ma_vectorized():
    """Verify Hull MA runs correctly and matches expected values for simple input."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 4

    hma = IndicatorLibrary.hull_ma(prices, period)

    # Just verify it runs and returns same shape
    assert len(hma) == len(prices)

    # Check NaNs at start
    assert np.isnan(hma[0])
    assert np.isnan(hma[3])
    assert not np.isnan(hma[4])

    # Check last value
    assert not np.isnan(hma[-1])
    assert 9.0 < hma[-1] < 11.0


def test_zlema_vectorized():
    """Verify ZLEMA runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5

    zlema = IndicatorLibrary.zlema(prices, period)

    # Check shape
    assert len(zlema) == len(prices)

    # EWM starts from first value
    assert not np.isnan(zlema[0])
    assert not np.isnan(zlema[-1])

    # ZLEMA should react faster than regular EMA
    assert zlema[-1] > 6.0


def test_zlema_lag_reduction():
    """Verify ZLEMA reduces lag compared to standard EMA."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 6

    zlema = IndicatorLibrary.zlema(prices, period)
    ema = IndicatorLibrary.ema(prices, period)

    # ZLEMA should be closer to current price than EMA (less lag)
    assert zlema[-1] > ema[-1]


def test_t3_vectorized():
    """Verify T3 runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5

    t3 = IndicatorLibrary.t3(prices, period)

    # Check shape
    assert len(t3) == len(prices)

    # EWM starts from first value
    assert not np.isnan(t3[0])
    assert not np.isnan(t3[-1])

    # T3 should be smoothed
    assert 5.0 < t3[-1] < 10.0


def test_t3_accuracy():
    """Verify T3 formula combination of EMAs."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    period = 3
    vfactor = 0.7

    t3 = IndicatorLibrary.t3(prices, period, vfactor)

    # Manual calculation
    c1 = -vfactor ** 3
    c2 = 3 * vfactor ** 2 + 3 * vfactor ** 3
    c3 = -6 * vfactor ** 2 - 3 * vfactor - 3 * vfactor ** 3
    c4 = 1 + 3 * vfactor + vfactor ** 3 + 3 * vfactor ** 2

    ema1 = pd.Series(prices).ewm(span=period, adjust=False).mean().values
    ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
    ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
    ema4 = pd.Series(ema3).ewm(span=period, adjust=False).mean().values
    ema5 = pd.Series(ema4).ewm(span=period, adjust=False).mean().values
    ema6 = pd.Series(ema5).ewm(span=period, adjust=False).mean().values

    expected = c1 * ema6 + c2 * ema5 + c3 * ema4 + c4 * ema3

    np.testing.assert_array_almost_equal(t3, expected, decimal=10)


def test_vwma_vectorized():
    """Verify VWMA runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    volume = np.array([100, 150, 120, 180, 200, 160, 140, 190, 170, 130])
    period = 4

    vwma = IndicatorLibrary.vwma(prices, volume, period)

    # Check shape
    assert len(vwma) == len(prices)

    # Check NaNs at start (period-1)
    assert np.isnan(vwma[0])
    assert np.isnan(vwma[2])
    assert not np.isnan(vwma[3])

    # Check last value
    assert not np.isnan(vwma[-1])
    assert 14.0 < vwma[-1] < 20.0


def test_vwma_accuracy():
    """Verify VWMA calculation: sum(price*volume) / sum(volume)."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0])
    volume = np.array([100, 200, 150, 180, 120])
    period = 3

    vwma = IndicatorLibrary.vwma(prices, volume, period)

    # Manual calculation for first valid point (index 2)
    pv = prices * volume
    expected = np.sum(pv[:3]) / np.sum(volume[:3])

    assert np.isclose(vwma[2], expected, atol=1e-10)


def test_vwma_volume_impact():
    """Verify VWMA is influenced by volume."""
    prices = np.array([10.0, 20.0, 10.0, 20.0])
    # High volume at low price
    volume_low = np.array([1000, 10, 1000, 10])
    # High volume at high price
    volume_high = np.array([10, 1000, 10, 1000])

    vwma_low = IndicatorLibrary.vwma(prices, volume_low, period=2)
    vwma_high = IndicatorLibrary.vwma(prices, volume_high, period=2)

    # VWMA with high volume at low price should be lower
    assert vwma_low[2] < vwma_high[2]


def test_smma_vectorized():
    """Verify SMMA runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5

    smma = IndicatorLibrary.smma(prices, period)

    # Check shape
    assert len(smma) == len(prices)

    # SMMA initializes with zeros, then computes from period-1
    assert smma[0] == 0.0
    assert smma[3] == 0.0
    assert smma[4] > 0.0  # First valid value at period-1

    # Check last value
    assert not np.isnan(smma[-1])
    assert 14.0 < smma[-1] < 19.0


def test_smma_accuracy():
    """Verify SMMA recursive formula."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    period = 3

    smma = IndicatorLibrary.smma(prices, period)

    # Manual calculation
    expected = np.zeros_like(prices)
    expected[:period-1] = np.nan
    expected[period-1] = np.mean(prices[:period])

    for i in range(period, len(prices)):
        expected[i] = (expected[i-1] * (period - 1) + prices[i]) / period

    np.testing.assert_array_almost_equal(smma[period-1:], expected[period-1:], decimal=10)


def test_ema_vectorized():
    """Verify EMA runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5

    ema = IndicatorLibrary.ema(prices, period)

    # Check shape
    assert len(ema) == len(prices)

    # EWM starts from first value
    assert not np.isnan(ema[0])
    assert not np.isnan(ema[-1])

    # EMA should be smoothed
    assert 14.0 < ema[-1] < 19.0


def test_ema_accuracy():
    """Verify EMA matches pandas ewm."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    period = 3

    ema = IndicatorLibrary.ema(prices, period)

    # Expected from pandas
    expected = pd.Series(prices).ewm(span=period, adjust=False).mean().values

    np.testing.assert_array_almost_equal(ema, expected, decimal=10)


def test_sma_vectorized():
    """Verify SMA runs correctly and returns expected shape."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5

    sma = IndicatorLibrary.sma(prices, period)

    # Check shape
    assert len(sma) == len(prices)

    # Check NaNs at start (period-1)
    assert np.isnan(sma[0])
    assert np.isnan(sma[3])
    assert not np.isnan(sma[4])

    # Check last value (average of last 5)
    assert not np.isnan(sma[-1])
    assert np.isclose(sma[-1], np.mean(prices[-5:]))


def test_sma_accuracy():
    """Verify SMA matches simple average."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    period = 3

    sma = IndicatorLibrary.sma(prices, period)

    # Manual calculation for first valid point
    expected = np.mean(prices[:3])

    assert np.isclose(sma[2], expected, atol=1e-10)


def test_sma_comparison_with_ema():
    """Verify SMA reacts slower than EMA to price changes."""
    prices = np.array([10.0, 10.0, 10.0, 10.0, 20.0, 20.0, 20.0, 20.0, 20.0])
    period = 4

    sma = IndicatorLibrary.sma(prices, period)
    ema = IndicatorLibrary.ema(prices, period)

    # EMA should react faster to the jump at index 4
    # At index 5 (first point after jump with enough data), EMA > SMA
    assert ema[5] > sma[5]
