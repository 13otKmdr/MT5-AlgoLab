import numpy as np
import pandas as pd
import pytest
from DiscoveryEngine.indicators.baseline.frama import FRAMA

def test_frama_chronological_processing():
    """Verify FRAMA processes data chronologically and produces valid output."""
    # Create a simple trend
    n = 100
    prices = np.linspace(10, 20, n)
    high = prices + 0.5
    low = prices - 0.5
    close = prices

    indicator = FRAMA()
    period = 10
    result = indicator.calculate(None, high, low, close, None, period=period)

    # Check shape
    assert len(result) == n

    # Check initial NaNs
    # Lookback is 2*period. Values before index 2*period-1 should be NaN.
    # The first valid value is at 2*period-1 (initialized to price).
    expected_nan_count = 2 * period - 1
    assert np.sum(np.isnan(result[:expected_nan_count])) == expected_nan_count

    # Check valid values
    assert not np.isnan(result[expected_nan_count])
    assert not np.any(np.isnan(result[expected_nan_count:]))

    # Check values follow price trend
    # Since prices are rising linearly, FRAMA should follow
    assert result[-1] > result[expected_nan_count]
    assert np.all(np.diff(result[expected_nan_count:]) >= -0.01) # Monotonically increasing (mostly)

def test_frama_flat_price():
    """Verify FRAMA on flat price."""
    n = 50
    prices = np.full(n, 100.0)
    high = prices + 0.5
    low = prices - 0.5
    close = prices

    indicator = FRAMA()
    period = 5
    result = indicator.calculate(None, high, low, close, None, period=period)

    # After initialization, FRAMA should stay at 100
    start_idx = 2 * period - 1
    assert result[start_idx] == 100.0
    assert np.allclose(result[start_idx:], 100.0)

def test_frama_empty_input():
    """Verify FRAMA handles empty input."""
    indicator = FRAMA()
    result = indicator.calculate(np.array([]), np.array([]), np.array([]), np.array([]), np.array([]))
    assert len(result) == 0

def test_frama_short_input():
    """Verify FRAMA handles input shorter than lookback."""
    n = 10
    prices = np.ones(n)
    indicator = FRAMA()
    period = 10 # Requires 20 points
    result = indicator.calculate(None, prices, prices, prices, None, period=period)

    assert len(result) == n
    assert np.all(np.isnan(result))
