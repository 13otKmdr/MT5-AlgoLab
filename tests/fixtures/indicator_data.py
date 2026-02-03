"""
Pytest fixtures for indicator testing
Provides OHLCV data fixtures compatible with DiscoveryEngine indicator patterns
"""
import numpy as np
import pytest


@pytest.fixture
def sample_ohlcv_data():
    """Generate sample OHLCV data for indicator testing.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    high = np.array([1.1, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1, 8.1, 9.1, 10.1])
    low = np.array([0.9, 1.9, 2.9, 3.9, 4.9, 5.9, 6.9, 7.9, 8.9, 9.9])
    close = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    volume = np.array([100, 110, 120, 130, 140, 150, 160, 170, 180, 190])

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_data_20():
    """Generate extended OHLCV data (20 bars) for indicator testing.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    n = 20
    open_p = np.arange(1, n + 1, dtype=float)
    high = open_p + 0.1
    low = open_p - 0.1
    close = open_p.copy()
    volume = np.arange(100, 100 + n * 10, 10)

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_data_50():
    """Generate extended OHLCV data (50 bars) for testing longer-period indicators.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    n = 50
    base = 100.0

    # Generate realistic price movement
    np.random.seed(42)
    close = base + np.cumsum(np.random.normal(0, 0.5, n))
    high = close + np.abs(np.random.normal(0, 0.2, n))
    low = close - np.abs(np.random.normal(0, 0.2, n))
    open_p = np.roll(close, 1)
    open_p[0] = base
    volume = np.random.randint(1000, 10000, n)

    # Ensure high >= max(open, close) and low <= min(open, close)
    high = np.maximum.reduce([open_p, close, high])
    low = np.minimum.reduce([open_p, close, low])

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_trending_up():
    """Generate OHLCV data with strong uptrend for indicator testing.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    n = 20
    open_p = np.linspace(100, 120, n)
    close = open_p + 0.5  # Close higher than open (bullish)
    high = close + 0.3
    low = open_p - 0.2
    volume = np.linspace(1000, 2000, n)

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_trending_down():
    """Generate OHLCV data with strong downtrend for indicator testing.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    n = 20
    open_p = np.linspace(120, 100, n)
    close = open_p - 0.5  # Close lower than open (bearish)
    high = open_p + 0.2
    low = close - 0.3
    volume = np.linspace(1000, 2000, n)

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_sideways():
    """Generate OHLCV data with sideways/ranging price action.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    n = 20
    base = 100.0
    np.random.seed(42)

    # Small random fluctuations around base
    close = base + np.random.normal(0, 0.5, n)
    open_p = np.roll(close, 1)
    open_p[0] = base
    high = np.maximum(open_p, close) + 0.2
    low = np.minimum(open_p, close) - 0.2
    volume = np.random.randint(1000, 1500, n)

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_volatile():
    """Generate OHLCV data with high volatility for indicator testing.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    n = 20
    base = 100.0
    np.random.seed(42)

    # Large swings
    close = base + np.cumsum(np.random.normal(0, 2.0, n))
    high = close + np.abs(np.random.normal(0, 1.0, n))
    low = close - np.abs(np.random.normal(0, 1.0, n))
    open_p = np.roll(close, 1)
    open_p[0] = base
    volume = np.random.randint(5000, 10000, n)  # Higher volume with volatility

    # Ensure high >= max(open, close) and low <= min(open, close)
    high = np.maximum.reduce([open_p, close, high])
    low = np.minimum.reduce([open_p, close, low])

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_with_nan():
    """Generate OHLCV data with NaN values for testing edge cases.

    Returns:
        tuple: (open_p, high, low, close, volume) as numpy arrays
    """
    n = 15
    open_p = np.arange(1, n + 1, dtype=float)
    high = open_p + 0.1
    low = open_p - 0.1
    close = open_p.copy()
    volume = np.arange(100, 100 + n * 10, 10)

    # Insert NaN values at various positions
    close[5] = np.nan
    close[10] = np.nan

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_empty():
    """Generate empty OHLCV arrays for testing edge cases.

    Returns:
        tuple: (open_p, high, low, close, volume) as empty numpy arrays
    """
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    close = np.array([])
    volume = np.array([])

    return open_p, high, low, close, volume


@pytest.fixture
def sample_ohlcv_single_value():
    """Generate OHLCV data with single value for testing edge cases.

    Returns:
        tuple: (open_p, high, low, close, volume) as single-element numpy arrays
    """
    open_p = np.array([100.0])
    high = np.array([100.5])
    low = np.array([99.5])
    close = np.array([100.0])
    volume = np.array([1000])

    return open_p, high, low, close, volume


@pytest.fixture
def sample_close_prices():
    """Generate simple close price array for basic indicator tests.

    Returns:
        np.ndarray: Array of close prices
    """
    return np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])


@pytest.fixture
def sample_close_prices_20():
    """Generate extended close price array (20 bars).

    Returns:
        np.ndarray: Array of close prices
    """
    return np.arange(1, 21, dtype=float)


@pytest.fixture
def sample_close_prices_trending():
    """Generate trending close prices for indicator testing.

    Returns:
        np.ndarray: Array of trending close prices
    """
    return np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0])


@pytest.fixture
def sample_close_prices_volatile():
    """Generate volatile close prices for indicator testing.

    Returns:
        np.ndarray: Array of volatile close prices
    """
    return np.array([100.0, 105.0, 95.0, 110.0, 90.0, 115.0, 85.0, 120.0, 80.0, 125.0])
