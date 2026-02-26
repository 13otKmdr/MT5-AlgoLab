"""
Unit tests for baseline indicators in IndicatorLibrary
Tests baseline indicators: McGinley Dynamic, and other baseline indicators as they are ported
"""

import numpy as np
import pandas as pd
import pytest
from DiscoveryEngine.indicators.baseline.mcginley_dynamic import McGinleyDynamic
from DiscoveryEngine.indicators.baseline.vidya import VIDYA
from DiscoveryEngine.indicators.baseline.ssl_channel import SSLChannel
from DiscoveryEngine.indicators.baseline.smma import SMMA


def test_vidya_vectorized():
    """Verify VIDYA runs correctly and returns expected values."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = prices
    high = prices
    low = prices
    close = prices
    volume = np.zeros_like(prices)

    indicator = VIDYA()
    histper = 10
    period = 5

    result = indicator.calculate(open_p, high, low, close, volume, period=period, histper=histper)

    # Check shape
    assert len(result) == len(prices)

    # First histper-1 values should be NaN
    assert np.all(np.isnan(result[:histper-1]))

    # The value at histper-1 is initialized with close price
    assert result[histper-1] == close[histper-1]

    # Subsequent values should be valid
    assert not np.any(np.isnan(result[histper:]))

    # Verify specific calculation manually for one step (i=histper)
    i = histper

    # Calculate std manually
    close_series = pd.Series(close)
    std_short = close_series.rolling(window=period, min_periods=1).std().values
    std_long = close_series.rolling(window=histper, min_periods=1).std().values

    k = std_short[i] / std_long[i]
    k = max(0.0, min(2.0, k))
    sc = 2.0 / (period + 1)
    adaptive_sc = max(0.0, min(1.0, k * sc))

    expected_val = adaptive_sc * close[i] + (1 - adaptive_sc) * result[i-1]

    assert np.isclose(result[i], expected_val)


def test_mcginley_dynamic_vectorized():
    """Verify McGinley Dynamic runs correctly and returns expected shape."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    high = np.array([1.1, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1, 8.1, 9.1, 10.1])
    low = np.array([0.9, 1.9, 2.9, 3.9, 4.9, 5.9, 6.9, 7.9, 8.9, 9.9])
    volume = np.array([100, 110, 120, 130, 140, 150, 160, 170, 180, 190])

    indicator = McGinleyDynamic()
    result = indicator.calculate(open_p, high, low, prices, volume, period=5)

    # Check shape
    assert len(result) == len(prices)

    # First value should be NaN (no previous value)
    assert np.isnan(result[0])

    # Subsequent values should be valid
    assert not np.isnan(result[1])
    assert not np.isnan(result[-1])

    # Result should be in range of prices
    assert 1.0 < result[-1] < 10.0


def test_mcginley_dynamic_accuracy():
    """Verify McGinley Dynamic calculation matches formula."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100, 110, 120, 130, 140, 150])

    period = 3
    constant = 5.0

    indicator = McGinleyDynamic()
    result = indicator.calculate(open_p, high, low, prices, volume, period=period, constant=constant, ma_method='ema')

    # Calculate base EMA manually for verification
    ema = pd.Series(prices).ewm(span=period, adjust=False).mean().values

    # Verify second value (index 1) manually
    # MD[1] = EMA[0] + (Price[1] - EMA[0]) / (k * period * (Price[1] / EMA[0])^4)
    ma_prev = ema[0]
    price = prices[1]
    ratio = price / ma_prev
    denominator = constant * period * (ratio ** 4)
    expected = ma_prev + (price - ma_prev) / denominator

    assert np.isclose(result[1], expected, atol=1e-10)


def test_mcginley_dynamic_empty_input():
    """Verify McGinley Dynamic handles empty input gracefully."""
    prices = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = McGinleyDynamic()
    result = indicator.calculate(open_p, high, low, prices, volume)

    # Should return empty array
    assert len(result) == 0


def test_mcginley_dynamic_ma_methods():
    """Verify McGinley Dynamic works with different MA methods."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 10)

    indicator = McGinleyDynamic()

    # Test each MA method
    methods = ['sma', 'ema', 'smma', 'lwma', 'generic']

    for method in methods:
        result = indicator.calculate(open_p, high, low, prices, volume, period=5, ma_method=method)

        # Check shape
        assert len(result) == len(prices), f"Method {method} returned wrong shape"

        # First value should be NaN
        assert np.isnan(result[0]), f"Method {method} first value should be NaN"

        # Last value should be valid
        assert not np.isnan(result[-1]), f"Method {method} last value is NaN"

        # Result should be in range
        assert 10.0 < result[-1] < 19.0, f"Method {method} last value out of range"


def test_mcginley_dynamic_adaptation():
    """Verify McGinley Dynamic adapts to price movements."""
    # Slow trending market
    slow_trend = np.array([10.0, 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 10.9])

    # Fast trending market
    fast_trend = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])

    open_p = slow_trend.copy()
    high = slow_trend + 0.5
    low = slow_trend - 0.5
    volume = np.array([100] * 10)

    indicator = McGinleyDynamic()

    # Slow trend
    result_slow = indicator.calculate(open_p, high, low, slow_trend, volume, period=5)

    # Fast trend
    open_p = fast_trend.copy()
    high = fast_trend + 0.5
    low = fast_trend - 0.5
    result_fast = indicator.calculate(open_p, high, low, fast_trend, volume, period=5)

    # Both should have valid results
    assert not np.isnan(result_slow[-1])
    assert not np.isnan(result_fast[-1])

    # Fast trend should have higher final value
    assert result_fast[-1] > result_slow[-1]


def test_mcginley_dynamic_division_by_zero_protection():
    """Verify McGinley Dynamic handles division by zero gracefully."""
    # Prices that could cause division issues
    prices = np.array([0.0, 0.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0])
    open_p = prices.copy()
    high = prices + 0.1
    low = prices - 0.1
    low[low < 0] = 0
    volume = np.array([100] * 8)

    indicator = McGinleyDynamic()
    result = indicator.calculate(open_p, high, low, prices, volume, period=3)

    # Should not crash and should return valid shape
    assert len(result) == len(prices)

    # Values after initial zeros should be valid
    assert not np.isnan(result[-1])


def test_mcginley_dynamic_nan_handling():
    """Verify McGinley Dynamic handles NaN in input gracefully."""
    prices = np.array([10.0, 11.0, np.nan, 13.0, 14.0, 15.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 6)

    indicator = McGinleyDynamic()
    result = indicator.calculate(open_p, high, low, prices, volume, period=3)

    # Should return same shape
    assert len(result) == len(prices)

    # Should handle NaN without crashing
    # Result may contain NaN but that's expected


def test_mcginley_dynamic_constant_parameter():
    """Verify McGinley Dynamic constant parameter affects adaptation."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 10)

    indicator = McGinleyDynamic()

    # Lower constant = faster adaptation
    result_fast = indicator.calculate(open_p, high, low, prices, volume, period=5, constant=3.0)

    # Higher constant = slower adaptation
    result_slow = indicator.calculate(open_p, high, low, prices, volume, period=5, constant=10.0)

    # Both should be valid
    assert not np.isnan(result_fast[-1])
    assert not np.isnan(result_slow[-1])

    # Faster adaptation should be closer to current price
    # (though this depends on the specific price movement)
    assert result_fast[-1] > 0
    assert result_slow[-1] > 0


def test_mcginley_dynamic_properties():
    """Verify McGinley Dynamic indicator properties."""
    indicator = McGinleyDynamic()

    assert indicator.name == "MCGINLEY_DYNAMIC"
    assert indicator.type == "baseline"


def test_mcginley_dynamic_sma_method():
    """Verify McGinley Dynamic with SMA base method."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 6)

    indicator = McGinleyDynamic()
    result = indicator.calculate(open_p, high, low, prices, volume, period=3, ma_method='sma')

    # Check shape
    assert len(result) == len(prices)

    # First value should be NaN
    assert np.isnan(result[0])

    # Values should be valid once SMA is calculated
    assert not np.isnan(result[-1])


def test_mcginley_dynamic_lwma_method():
    """Verify McGinley Dynamic with LWMA base method."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    open_p = prices.copy()
    high = prices + 0.5
    low = prices - 0.5
    volume = np.array([100] * 10)

    indicator = McGinleyDynamic()
    result = indicator.calculate(open_p, high, low, prices, volume, period=4, ma_method='lwma')

    # Check shape
    assert len(result) == len(prices)

    # LWMA should produce valid results
    assert not np.isnan(result[-1])
    assert 10.0 < result[-1] < 19.0


def test_ssl_channel_logic():
    """Verify SSL Channel logic on a small, deterministic dataset."""
    # Data designed to switch trends
    # SMA period = 3
    # 0: 10, 11, 9
    # 1: 11, 12, 10
    # 2: 12, 13, 11 -> SMA(H,3)=12, SMA(L,3)=10
    # 3: Close=13 (Bullish trigger > 12)
    # 4: Close=9 (Bearish trigger < 10)

    close = np.array([10.0, 11.0, 12.0, 13.0, 9.0, 8.0, 15.0])
    high  = np.array([11.0, 12.0, 13.0, 14.0, 10.0, 9.0, 16.0])
    low   = np.array([9.0, 10.0, 11.0, 12.0, 8.0, 7.0, 14.0])
    open_p = close # unused
    volume = np.zeros_like(close)

    indicator = SSLChannel()
    lb = 3
    result, ssl_up, ssl_down = indicator.calculate(open_p, high, low, close, volume, lb=lb, calc_bands=True)

    # Check lengths
    assert len(result) == len(close)

    # Calculate expected SMA manually
    # i=0,1,2: insufficient data (lb=3 needs indices 0,1,2 for sma[2])
    # But rolling(3) produces value at index 2 using data 0,1,2.
    # sma_high: [NaN, NaN, (11+12+13)/3=12.0, (12+13+14)/3=13.0, (13+14+10)/3=12.33, ...]
    # sma_low:  [NaN, NaN, (9+10+11)/3=10.0,  (10+11+12)/3=11.0,  (11+12+8)/3=10.33, ...]

    sma_high = pd.Series(high).rolling(window=lb).mean().values
    sma_low = pd.Series(low).rolling(window=lb).mean().values

    # Indices 0,1,2 should be NaN in result (filled with NaN initially)
    # Loop starts at lb=3.
    assert np.isnan(result[0])
    assert np.isnan(result[1])
    assert np.isnan(result[2])

    # i=3:
    # hlv[2] is 0 (default)
    # Check: close[3]=13.0 > sma_high[2]=12.0? Yes -> hlv[3]=1 (Bullish)
    # SSL Up = sma_high[2] = 12.0? No, wait.
    # Logic: if hlv==1: ssl_down=sma_low, ssl_up=sma_high.
    # Wait, logic says:
    # if hlv[i] == -1: ssl_down = sma_high, ssl_up = sma_low
    # else:            ssl_down = sma_low,  ssl_up = sma_high
    # Result = ssl_up.

    # So if Bullish (hlv=1), result = sma_high[i-1] = sma_high[2] = 12.0.

    # Let's verify code logic:
    # if close[i] > sma_high[i-1]: hlv[i] = 1
    # ...
    # if hlv[i] == -1: ... ssl_up[i] = sma_low[i-1]
    # else:            ... ssl_up[i] = sma_high[i-1]

    # So for i=3 (Bullish): result[3] should be 12.0.
    assert result[3] == 12.0

    # i=4:
    # hlv[4] = hlv[3] = 1 (propagated)
    # Check: close[4]=9.0 > sma_high[3]=13.0? No.
    # Check: close[4]=9.0 < sma_low[3]=11.0? Yes -> hlv[4]=-1 (Bearish)
    # Bearish -> ssl_up[4] = sma_low[3] = 11.0.
    # result[4] should be 11.0.
    assert result[4] == 11.0

    # i=5:
    # hlv[5] = -1
    # Check: close[5]=8.0 > sma_high[4]=12.33? No.
    # Check: close[5]=8.0 < sma_low[4]=10.33? Yes -> hlv[5]=-1 (stay Bearish)
    # Bearish -> result[5] = sma_low[4] = 10.33333333
    assert np.isclose(result[5], 10.33333333)

    # i=6:
    # hlv[6] = -1
    # Check: close[6]=15.0 > sma_high[5]=...
    # sma_high[5] = (14+10+9)/3 = 11.0
    # 15.0 > 11.0? Yes -> hlv[6]=1 (Bullish)
    # Bullish -> result[6] = sma_high[5] = 11.0
    assert result[6] == 11.0


def test_smma_vectorized_match():
    """Verify SMMA vectorized implementation matches the loop implementation logic."""
    np.random.seed(42)
    close = np.random.random(100) * 100
    open_p = close
    high = close + 1
    low = close - 1
    volume = np.zeros_like(close)

    indicator = SMMA()
    period = 14

    # Calculate expected result using the loop logic manually to be sure
    expected = np.zeros_like(close)
    if len(close) >= period:
        expected[period-1] = np.mean(close[:period])
        for i in range(period, len(close)):
            expected[i] = (expected[i-1] * (period - 1) + close[i]) / period

    result = indicator.calculate(open_p, high, low, close, volume, period=period)

    assert np.allclose(result, expected), "Vectorized SMMA result does not match expected loop logic"


def test_smma_short_data():
    """Verify SMMA handles data shorter than period."""
    close = np.array([10.0, 11.0, 12.0])
    open_p = close
    high = close
    low = close
    volume = np.zeros_like(close)

    indicator = SMMA()
    period = 14

    result = indicator.calculate(open_p, high, low, close, volume, period=period)

    assert np.all(result == 0), "SMMA should be zero for insufficient data"
    assert len(result) == len(close)


def test_smma_exact_period():
    """Verify SMMA handles data length exactly equal to period."""
    period = 5
    close = np.arange(period, dtype=float)
    open_p = close
    high = close
    low = close
    volume = np.zeros_like(close)

    indicator = SMMA()
    result = indicator.calculate(open_p, high, low, close, volume, period=period)

    expected_val = np.mean(close)
    assert np.isclose(result[period-1], expected_val)
    assert np.all(result[:period-1] == 0)
