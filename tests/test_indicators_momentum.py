import numpy as np
import pandas as pd
import pytest
from DiscoveryEngine.indicators.library import IndicatorLibrary


def test_impulse_macd():
    """Test Impulse MACD indicator"""
    prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
    result = IndicatorLibrary.impulse_macd(prices, fast=3, slow=6, signal=2)

    # Check shape
    assert len(result) == len(prices)

    # With increasing prices, histogram should be positive at the end
    assert result[-1] > 0

    # Test with constant prices
    constant_prices = np.full(50, 100.0)
    constant_result = IndicatorLibrary.impulse_macd(constant_prices)
    # With constant prices, MACD histogram should be near zero
    assert np.allclose(constant_result, 0.0, atol=1e-10)


def test_trix():
    """Test TRIX indicator"""
    prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
    result = IndicatorLibrary.trix(prices, period=5)

    # Check shape
    assert len(result) == len(prices)

    # First value should be 0 (no previous value for calculation)
    assert result[0] == 0

    # With increasing prices, TRIX should be positive
    assert result[-1] > 0

    # Test with constant prices
    constant_prices = np.full(50, 100.0)
    constant_result = IndicatorLibrary.trix(constant_prices, period=14)
    # With constant prices, TRIX should be 0 (no change)
    assert np.all(constant_result[1:] == 0)


def test_rsi():
    """Test RSI indicator"""
    # Create simple price sequence: up then down
    prices = np.array([100, 102, 104, 106, 108, 106, 104, 102, 100, 98])
    result = IndicatorLibrary.rsi(prices, period=5)

    # Check shape
    assert len(result) == len(prices)

    # RSI should be between 0 and 100
    valid_values = result[~np.isnan(result)]
    assert np.all(valid_values >= 0)
    assert np.all(valid_values <= 100)

    # Test with constant prices
    constant_prices = np.full(50, 100.0)
    constant_result = IndicatorLibrary.rsi(constant_prices, period=14)
    # With constant prices, RSI should be 0 or 50
    assert constant_result[-1] == 0 or constant_result[-1] == 50


def test_stochastic():
    """Test Stochastic %K indicator"""
    high = np.array([105, 108, 110, 112, 115])
    low = np.array([95, 98, 100, 102, 105])
    close = np.array([100, 106, 105, 110, 112])

    result = IndicatorLibrary.stochastic(high, low, close, k_period=3)

    # Check shape
    assert len(result) == len(close)

    # First k_period-1 values should be 0
    assert result[0] == 0
    assert result[1] == 0

    # Values should be between 0 and 100
    assert result[-1] >= 0
    assert result[-1] <= 100

    # Test extreme case: close at highest high
    high2 = np.array([100, 105, 110])
    low2 = np.array([90, 95, 100])
    close2 = np.array([95, 105, 110])
    result2 = IndicatorLibrary.stochastic(high2, low2, close2, k_period=3)
    # Close at highest high should give 100
    assert result2[-1] == 100


def test_williams_r():
    """Test Williams %R indicator"""
    high = np.array([105, 108, 110, 112, 115])
    low = np.array([95, 98, 100, 102, 105])
    close = np.array([100, 106, 105, 110, 112])

    result = IndicatorLibrary.williams_r(high, low, close, period=3)

    # Check shape
    assert len(result) == len(close)

    # First period-1 values should be 0
    assert result[0] == 0
    assert result[1] == 0

    # Values should be between -100 and 0
    assert result[-1] >= -100
    assert result[-1] <= 0

    # Test extreme case: close at highest high
    high2 = np.array([100, 105, 110])
    low2 = np.array([90, 95, 100])
    close2 = np.array([95, 105, 110])
    result2 = IndicatorLibrary.williams_r(high2, low2, close2, period=3)
    # Close at highest high: (110 - 110) / (110 - 100) * -100 = 0
    assert result2[-1] == 0


def test_cci():
    """Test Commodity Channel Index (from IndicatorLibrary)"""
    high = np.array([105, 108, 110, 112, 115])
    low = np.array([95, 98, 100, 102, 105])
    close = np.array([100, 106, 105, 110, 112])

    result = IndicatorLibrary.cci(high, low, close, period=3)

    # Check shape
    assert len(result) == len(close)

    # First period-1 values should be 0
    assert result[0] == 0
    assert result[1] == 0

    # Test with constant prices (should handle division by zero)
    constant_high = np.full(50, 105)
    constant_low = np.full(50, 95)
    constant_close = np.full(50, 100)
    constant_result = IndicatorLibrary.cci(constant_high, constant_low, constant_close, period=20)
    # Should handle gracefully (return 0 when mean deviation is 0)
    assert np.all(constant_result[19:] == 0)


def test_mfi():
    """Test Money Flow Index"""
    high = np.array([105, 108, 110, 112, 115, 118, 120])
    low = np.array([95, 98, 100, 102, 105, 108, 110])
    close = np.array([100, 106, 105, 110, 112, 115, 118])
    volume = np.array([1000, 1100, 900, 1200, 1050, 1150, 1100])

    result = IndicatorLibrary.mfi(high, low, close, volume, period=3)

    # Check shape
    assert len(result) == len(close)

    # MFI should be between 0 and 100
    assert result[-1] >= 0
    assert result[-1] <= 100

    # Test with random data
    N = 100
    np.random.seed(42)
    rand_high = 100 + np.cumsum(np.random.rand(N))
    rand_low = rand_high - 5
    rand_close = rand_low + np.random.rand(N) * 5
    rand_volume = 1000 + np.random.randint(-200, 200, N)
    rand_result = IndicatorLibrary.mfi(rand_high, rand_low, rand_close, rand_volume, period=14)
    # Check all values are in range
    valid_mask = rand_result >= 0
    assert np.all(rand_result[valid_mask] >= 0)
    assert np.all(rand_result[valid_mask] <= 100)


def test_roc():
    """Test Rate of Change"""
    prices = np.array([100, 102, 104, 106, 108, 110])

    result = IndicatorLibrary.roc(prices, period=3)

    # Check shape
    assert len(result) == len(prices)

    # First 'period' values should be 0
    assert result[0] == 0
    assert result[1] == 0
    assert result[2] == 0

    # ROC at index 5: (110 - 104) / 104 * 100 = 6 / 104 * 100 ≈ 5.77
    expected = ((110 - 104) / 104) * 100
    assert np.isclose(result[5], expected, atol=0.01)

    # Test with constant prices
    constant_prices = np.full(50, 100.0)
    constant_result = IndicatorLibrary.roc(constant_prices, period=12)
    # With constant prices, ROC should be 0
    assert np.all(constant_result[12:] == 0)


def test_momentum():
    """Test Momentum indicator"""
    prices = np.array([100, 102, 104, 106, 108, 110, 112])

    result = IndicatorLibrary.momentum(prices, period=3)

    # Check shape
    assert len(result) == len(prices)

    # First 'period' values should be 0
    assert result[0] == 0
    assert result[1] == 0
    assert result[2] == 0

    # Momentum at index 6: prices[6] - prices[3] = 112 - 106 = 6
    assert np.isclose(result[6], 6, atol=0.01)

    # Test with constant prices
    constant_prices = np.full(50, 100.0)
    constant_result = IndicatorLibrary.momentum(constant_prices, period=10)
    # With constant prices, momentum should be 0
    assert np.all(constant_result[10:] == 0)


def test_qqe():
    """Test Quantitative Qualitative Estimation"""
    prices = np.array([100, 102, 104, 106, 108, 110, 112, 114, 116, 118, 120, 122, 124, 126, 128])

    result = IndicatorLibrary.qqe(prices, period=5)

    # Check shape
    assert len(result) == len(prices)

    # QQE is based on smoothed RSI, should follow trend
    # In uptrend, QQE should be high
    assert result[-1] > 50

    # Test with strong uptrend
    uptrend_prices = np.linspace(100, 200, 50)
    uptrend_result = IndicatorLibrary.qqe(uptrend_prices, period=14)
    # In strong uptrend, QQE should be above 50
    assert uptrend_result[-1] > 50


def test_ppo():
    """Test Percentage Price Oscillator"""
    prices = np.array([100, 102, 104, 106, 108, 110, 112, 114, 116, 118])

    result = IndicatorLibrary.ppo(prices, fast=5, slow=10)

    # Check shape
    assert len(result) == len(prices)

    # PPO: ((EMA_fast - EMA_slow) / EMA_slow) * 100
    # With uptrend, fast EMA > slow EMA, so PPO > 0
    assert result[-1] > 0

    # Test with constant prices
    constant_prices = np.full(50, 100.0)
    constant_result = IndicatorLibrary.ppo(constant_prices)
    # With constant prices, EMAs are equal, so PPO should be 0
    assert np.allclose(constant_result, 0.0, atol=1e-10)

    # Test with downtrend
    downtrend_prices = np.linspace(200, 100, 50)
    downtrend_result = IndicatorLibrary.ppo(downtrend_prices, fast=5, slow=10)
    # In downtrend, fast EMA < slow EMA, so PPO < 0
    assert downtrend_result[-1] < 0


def test_ultimate_oscillator():
    """Test Ultimate Oscillator"""
    # Need at least 28 data points for the longest rolling window
    N = 30
    np.random.seed(42)
    high = 100 + np.cumsum(np.random.rand(N))
    low = high - 5
    close = low + np.random.rand(N) * 5

    result = IndicatorLibrary.ultimate_oscillator(high, low, close)

    # Check shape
    assert len(result) == len(close)

    # Ultimate Oscillator should produce valid values after 28-period window
    assert not np.isnan(result[-1])

    # Test with uptrend
    uptrend_high = np.linspace(100, 200, 50)
    uptrend_low = uptrend_high - 5
    uptrend_close = uptrend_high - 2
    uptrend_result = IndicatorLibrary.ultimate_oscillator(uptrend_high, uptrend_low, uptrend_close)
    # In strong uptrend, oscillator should be high
    assert uptrend_result[-1] > 50
