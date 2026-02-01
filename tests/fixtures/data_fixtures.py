"""
Test fixture utilities for synthetic data generation
Provides reusable fixtures for unit tests across discovery engine, indicators, and backtesting
"""
import numpy as np
import pandas as pd
from typing import Tuple, Dict

try:
    import pytest
    # Apply pytest.fixture decorator
    def fixture(func):
        return pytest.fixture(func)
except ImportError:
    # No-op decorator when pytest is not available
    def fixture(func):
        return func


@fixture
def sample_price_data() -> np.ndarray:
    """Generate simple monotonically increasing price data for basic tests"""
    return np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])


@fixture
def sample_price_data_with_trend() -> np.ndarray:
    """Generate price data with upward trend and noise"""
    np.random.seed(42)
    trend = np.linspace(100, 110, 50)
    noise = np.random.normal(0, 0.5, 50)
    return trend + noise


@fixture
def sample_ohlc_data() -> pd.DataFrame:
    """Generate synthetic OHLC candlestick data for testing"""
    np.random.seed(42)

    n = 100
    base_price = 100.0

    # Generate close prices with random walk
    close = np.cumsum(np.random.normal(0, 0.5, n)) + base_price

    # Generate high/low based on close
    high = close + np.abs(np.random.normal(0, 0.3, n))
    low = close - np.abs(np.random.normal(0, 0.3, n))

    # Generate open as previous close with small gap
    open_prices = np.roll(close, 1)
    open_prices[0] = base_price

    # Volume
    volume = np.random.randint(1000, 10000, n)

    df = pd.DataFrame({
        'open': open_prices,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume
    })

    # Ensure high >= max(open, close) and low <= min(open, close)
    df['high'] = df[['open', 'close', 'high']].max(axis=1)
    df['low'] = df[['open', 'close', 'low']].min(axis=1)

    return df


@fixture
def sample_price_series() -> pd.Series:
    """Generate pandas Series with price data and datetime index"""
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=50, freq='H')
    prices = 100 + np.cumsum(np.random.normal(0, 0.5, 50))
    return pd.Series(prices, index=dates)


@fixture
def sample_signals() -> np.ndarray:
    """Generate sample trading signals (-1, 0, 1) for testing"""
    return np.array([0, 1, 0, 0, -1, 0, 1, 0, 0, -1])


@fixture
def sample_alignment_arrays() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate sample arrays for testing alignment rules (One-Candle Rule)

    Returns:
        Tuple of (c1_signals, c2_aligned, vol_aligned)
    """
    c1_signals = np.array([0, 1, 0, 0, -1, 0, 0, 0])
    c2_aligned = np.array([False, True, False, True, True, False, True, True])
    vol_aligned = np.array([False, True, True, True, True, False, True, True])

    return c1_signals, c2_aligned, vol_aligned


@fixture
def sample_baseline_cross_data() -> Tuple[np.ndarray, np.ndarray]:
    """Generate sample price and baseline arrays for cross detection

    Returns:
        Tuple of (price, baseline)
    """
    price = np.array([1.0, 0.9, 1.1, 1.2, 1.0, 0.95, 1.05])
    baseline = np.array([1.0, 1.0, 1.0, 1.0, 1.1, 1.1, 1.1])

    return price, baseline


@fixture
def sample_bridge_too_far_data() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate sample data for testing Bridge Too Far rule

    Returns:
        Tuple of (signals, c1_buffer, baseline_cross)
    """
    signals = np.array([0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0])
    c1_buffer = np.array([-1, -1, -1, -1, -1, 1, 1, 1, 1, 1, 1, 0])
    baseline_cross = np.array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0])

    return signals, c1_buffer, baseline_cross


@fixture
def sample_sine_wave_data() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate sine wave price data for indicator testing

    Returns:
        Tuple of (prices, high, low)
    """
    x = np.linspace(0, 4 * np.pi, 100)
    prices = 100 + 10 * np.sin(x)
    high = prices + 1
    low = prices - 1

    return prices, high, low


@fixture
def sample_multi_asset_data() -> Dict[str, pd.DataFrame]:
    """Generate synthetic OHLC data for multiple assets

    Returns:
        Dict mapping symbol to DataFrame
    """
    np.random.seed(42)

    symbols = ['EURUSD', 'GBPUSD', 'USDJPY']
    base_prices = {'EURUSD': 1.1000, 'GBPUSD': 1.3000, 'USDJPY': 145.00}

    result = {}
    for symbol in symbols:
        n = 100
        base = base_prices[symbol]

        close = np.cumsum(np.random.normal(0, base * 0.001, n)) + base
        high = close + np.abs(np.random.normal(0, base * 0.0005, n))
        low = close - np.abs(np.random.normal(0, base * 0.0005, n))
        open_prices = np.roll(close, 1)
        open_prices[0] = base
        volume = np.random.randint(1000, 10000, n)

        df = pd.DataFrame({
            'open': open_prices,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume
        })

        df['high'] = df[['open', 'close', 'high']].max(axis=1)
        df['low'] = df[['open', 'close', 'low']].min(axis=1)

        result[symbol] = df

    return result


@fixture
def sample_indicator_output() -> np.ndarray:
    """Generate sample indicator output with NaN values (warmup period)

    Returns:
        Array with NaN values at start (typical for rolling indicators)
    """
    data = np.zeros(20)
    data[:5] = np.nan  # Warmup period
    data[5:] = np.random.normal(0, 1, 15)
    return data
