
import numpy as np
import pytest
from DiscoveryEngine.indicators.trigger.fisher_transform import FisherTransform

def test_fisher_transform_basic_validity():
    """Verify Fisher Transform returns valid values (fix for NaN bug)."""
    # Create sine wave
    x = np.linspace(0, 4*np.pi, 100)
    prices = 100 + 10 * np.sin(x)
    high = prices + 1
    low = prices - 1
    close = prices
    volume = np.ones_like(prices)
    open_p = prices

    ft = FisherTransform()
    fisher = ft.calculate(open_p, high, low, close, volume, period=10)

    # Check shape
    assert len(fisher) == len(high)

    # Check first few are NaN (rolling window) or handled
    # The rolling min/max will produce NaNs for first 9 elements
    # The value calculation will be NaN
    # The fix ensures subsequent values are NOT NaN

    # Check subsequent values are NOT NaN
    valid_part = fisher[10:]
    assert not np.isnan(valid_part).any(), "Fisher Transform produced NaNs in valid region"

    # Check values are float
    assert isinstance(fisher[-1], (float, np.floating))

def test_fisher_transform_values_range():
    """Verify Fisher Transform values are within reasonable range."""
    # Fisher transform is unbounded but typically within -5 to 5 for normal markets
    high = np.random.rand(100) * 10 + 100
    low = high - 1
    close = (high + low) / 2
    open_p = close
    volume = np.ones(100)

    ft = FisherTransform()
    fisher = ft.calculate(open_p, high, low, close, volume, period=10)

    # Filter NaNs
    valid_fisher = fisher[~np.isnan(fisher)]

    # Should not be empty
    assert len(valid_fisher) > 0

    # Extreme values check (just sanity check, it shouldn't be 1e308)
    assert np.all(np.abs(valid_fisher) < 100)

def test_fisher_transform_constant_input():
    """Verify Fisher Transform with constant input."""
    # If high/low are constant, value = 0 (median = min_low, max_high=min_low? No.)
    # If constant price: high=101, low=99.
    # median = 100.
    # max_high = 101. min_low = 99.
    # value = 2 * ((100 - 99) / (101 - 99) - 0.5)
    # value = 2 * (1 / 2 - 0.5) = 0.
    # fisher[i] = 0.5 * log((1+0)/(1-0)) + 0.5 * fisher[i-1] = 0.

    high = np.full(50, 101.0)
    low = np.full(50, 99.0)
    close = np.full(50, 100.0)
    open_p = close
    volume = np.ones(50)

    ft = FisherTransform()
    fisher = ft.calculate(open_p, high, low, close, volume, period=10)

    # After initial period, should be 0
    # Relax tolerance due to epsilon in range_val calculation
    assert np.allclose(fisher[10:], 0.0, atol=1e-8)

def test_fisher_transform_nan_propagation_fix():
    """Explicitly test that NaNs do not propagate indefinitely."""
    # This was the bug: if initial values are NaN, everything becomes NaN.
    high = np.linspace(100, 110, 20)
    low = high - 1
    close = (high + low) / 2
    open_p = close
    volume = np.ones(20)

    ft = FisherTransform()
    fisher = ft.calculate(open_p, high, low, close, volume, period=5)

    # Index 0-3 are NaN due to rolling window.
    # Index 4 should be valid if fixed.
    # If bug exists, index 4+ are NaN.

    assert np.isnan(fisher[0])
    assert not np.isnan(fisher[5]), "Fisher Transform failed to recover from initial NaNs"
    assert not np.isnan(fisher[-1])
