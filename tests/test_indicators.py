
import numpy as np
import pandas as pd
import pytest
from execution.indicators_library import IndicatorLibrary

def test_hull_ma_vectorized():
    """Verify Hull MA runs correctly and matches expected values for simple input."""
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 4

    # Just verify it runs and returns same shape
    hma = IndicatorLibrary.hull_ma(prices, period)
    assert len(hma) == len(prices)

    # Check NaNs at start
    # period=4.
    # wma_half (2) valid from index 1 (0-based)
    # wma_full (4) valid from index 3
    # raw_hma valid from index 3
    # hma (wma of raw_hma, sqrt(4)=2) valid from index 3 + (2-1) = 4.
    # So indices 0,1,2,3 should be NaN?
    # Let's check.
    assert np.isnan(hma[0])
    assert np.isnan(hma[3])
    assert not np.isnan(hma[4])

    # Check last value.
    # Input linear increasing. Hull MA of linear trend should be close to current price.
    assert not np.isnan(hma[-1])
    # For linear [1..10], HMA should track well.
    assert 9.0 < hma[-1] < 11.0

def test_fisher_transform_vectorized():
    """Verify Fisher Transform returns valid values (fix for NaN bug)."""
    # Create sine wave
    x = np.linspace(0, 4*np.pi, 100)
    prices = 100 + 10 * np.sin(x)
    high = prices + 1
    low = prices - 1

    fisher = IndicatorLibrary.fisher_transform(high, low, period=10)

    # Check shape
    assert len(fisher) == len(high)

    # Check first few are NaN (rolling window)
    # period=10 implies valid from index 9?
    # max_high/min_low valid from index 9.
    # value valid from index 9.
    # fisher (ewm) valid from index 9 (since ewm skips NaNs).
    assert np.isnan(fisher[0])
    assert np.isnan(fisher[8])
    assert not np.isnan(fisher[9])

    # Check subsequent values are NOT NaN
    valid_part = fisher[10:]
    assert not np.isnan(valid_part).any(), "Fisher Transform produced NaNs in valid region"

    # Check values are float
    assert isinstance(fisher[-1], (float, np.floating))
