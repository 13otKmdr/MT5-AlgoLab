"""
Unit tests for mapped confirmation indicators (confirmation category indicators
mapped to trigger/baseline/volume types).

These indicators were ported from the StoneHillFOREX Confirmation category
but mapped to appropriate types (trigger/baseline/volume) instead of creating
a confirmation type.
"""

import numpy as np
import pytest
from DiscoveryEngine.indicators.trigger.cmo import CMO
from DiscoveryEngine.indicators.trigger.laguerre import Laguerre
from DiscoveryEngine.indicators.trigger.pmo import PMO
from DiscoveryEngine.indicators.trigger.ehlers_cg import EhlersCG
from DiscoveryEngine.indicators.baseline.chandelier_exit import ChandelierExit
from DiscoveryEngine.indicators.baseline.half_trend import HalfTrend
from DiscoveryEngine.indicators.baseline.ssl_channel import SSLChannel


def test_cmo_mapped_indicator():
    """Test CMO (Chande Momentum Oscillator) - mapped from confirmation to trigger."""
    close = np.array(
        [
            10.0,
            11.0,
            12.0,
            11.0,
            13.0,
            14.0,
            13.0,
            15.0,
            16.0,
            15.0,
            17.0,
            18.0,
            17.0,
            19.0,
            20.0,
        ]
    )
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.ones(len(close)) * 100

    indicator = CMO()
    result = indicator.calculate(open_p, high, low, close, volume, period=9)

    # Check shape
    assert len(result) == len(close)

    # First 'period' values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])

    # CMO should be between -100 and +100
    valid_values = result[~np.isnan(result)]
    assert np.all(valid_values >= -100.1)  # Small tolerance
    assert np.all(valid_values <= 100.1)

    # Check indicator properties
    assert indicator.name == "CMO"
    assert indicator.type == "trigger"


def test_laguerre_mapped_indicator():
    """Test Laguerre indicator - mapped from confirmation to trigger."""
    close = np.linspace(10, 20, 20)
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.ones(len(close)) * 100

    indicator = Laguerre()
    result = indicator.calculate(open_p, high, low, close, volume, gamma=0.7)

    # Check shape
    assert len(result) == len(close)

    # First value should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])

    # Laguerre should be between 0 and 1
    valid_values = result[~np.isnan(result)]
    assert np.all(valid_values >= -0.01)  # Small tolerance
    assert np.all(valid_values <= 1.01)

    # Check indicator properties
    assert indicator.name == "LAGUERRE"
    assert indicator.type == "trigger"


def test_pmo_mapped_indicator():
    """Test PMO (Price Momentum Oscillator) - mapped from confirmation to trigger."""
    close = np.linspace(100, 120, 70)
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.ones(len(close)) * 100

    indicator = PMO()
    result = indicator.calculate(
        open_p, high, low, close, volume, ema_short=35, ema_long=20, signal_period=10
    )

    # Check shape
    assert len(result) == len(close)

    # Initial values should be NaN (insufficient data for double smoothing)
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])

    # Check indicator properties
    assert indicator.name == "PMO"
    assert indicator.type == "trigger"


def test_ehlers_cg_mapped_indicator():
    """Test Ehlers Center of Gravity - mapped from confirmation to trigger."""
    close = np.linspace(10, 20, 20)
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.ones(len(close)) * 100

    indicator = EhlersCG()
    result = indicator.calculate(open_p, high, low, close, volume, length=10)

    # Check shape
    assert len(result) == len(close)

    # First 'length-1' values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])

    # Check indicator properties
    assert indicator.name == "EHLERS_CG"
    assert indicator.type == "trigger"


def test_chandelier_exit_mapped_indicator():
    """Test Chandelier Exit - mapped from confirmation to baseline."""
    close = np.linspace(100, 120, 20)
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.ones(len(close)) * 100

    indicator = ChandelierExit()
    result = indicator.calculate(
        open_p,
        high,
        low,
        close,
        volume,
        range_period=7,
        atr_period=9,
        atr_multiplier=2.5,
    )

    # Check shape
    assert len(result) == len(close)

    # Initial values may be NaN (insufficient data)
    # Last value should be valid
    assert not np.isnan(result[-1])

    # Check indicator properties
    assert indicator.name == "CHANDELIER_EXIT"
    assert indicator.type == "baseline"


def test_half_trend_mapped_indicator():
    """Test HalfTrend - mapped from confirmation to baseline."""
    close = np.linspace(100, 120, 20)
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.ones(len(close)) * 100

    indicator = HalfTrend()
    result = indicator.calculate(open_p, high, low, close, volume, amplitude=2)

    # Check shape
    assert len(result) == len(close)

    # Initial values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])

    # Check indicator properties
    assert indicator.name == "HALF_TREND"
    assert indicator.type == "baseline"


def test_ssl_channel_mapped_indicator():
    """Test SSL Channel - mapped from confirmation to baseline."""
    close = np.linspace(100, 120, 15)
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.ones(len(close)) * 100

    indicator = SSLChannel()
    result = indicator.calculate(open_p, high, low, close, volume, lb=10)

    # Check shape
    assert len(result) == len(close)

    # First 'lb' values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])

    # Check indicator properties
    assert indicator.name == "SSL_CHANNEL"
    assert indicator.type == "baseline"


def test_cmo_edge_cases():
    """Test CMO edge cases."""
    # Empty array
    indicator = CMO()
    result = indicator.calculate(
        np.array([]), np.array([]), np.array([]), np.array([]), np.array([])
    )
    assert len(result) == 0

    # Insufficient data
    short_close = np.array([10.0, 11.0, 12.0])
    result = indicator.calculate(
        short_close, short_close, short_close, short_close, np.ones(3)
    )
    # Should return array with NaN for insufficient data
    assert len(result) == 3


def test_chandelier_exit_edge_cases():
    """Test Chandelier Exit edge cases."""
    indicator = ChandelierExit()

    # Empty array
    result = indicator.calculate(
        np.array([]), np.array([]), np.array([]), np.array([]), np.array([])
    )
    assert len(result) == 0

    # Insufficient data
    short_close = np.linspace(100, 110, 5)
    result = indicator.calculate(
        short_close, short_close + 1, short_close - 1, short_close, np.ones(5)
    )
    # Should return array with NaN for insufficient data
    assert len(result) == 5


def test_half_trend_edge_cases():
    """Test HalfTrend edge cases."""
    indicator = HalfTrend()

    # Empty array
    result = indicator.calculate(
        np.array([]), np.array([]), np.array([]), np.array([]), np.array([])
    )
    assert len(result) == 0

    # Insufficient data
    short_close = np.linspace(100, 102, 3)
    result = indicator.calculate(
        short_close,
        short_close + 1,
        short_close - 1,
        short_close,
        np.ones(3),
        amplitude=5,
    )
    # Should return array with NaN for insufficient data
    assert len(result) == 3


def test_ssl_channel_edge_cases():
    """Test SSL Channel edge cases."""
    indicator = SSLChannel()

    # Empty array
    result = indicator.calculate(
        np.array([]), np.array([]), np.array([]), np.array([]), np.array([])
    )
    assert len(result) == 0

    # Insufficient data
    short_close = np.linspace(100, 105, 5)
    result = indicator.calculate(
        short_close, short_close + 1, short_close - 1, short_close, np.ones(5), lb=10
    )
    # Should return array with NaN for insufficient data
    assert len(result) == 5


def test_laguerre_edge_cases():
    """Test Laguerre edge cases."""
    indicator = Laguerre()

    # Empty array
    result = indicator.calculate(
        np.array([]), np.array([]), np.array([]), np.array([]), np.array([])
    )
    assert len(result) == 0

    # Insufficient data
    short_close = np.array([10.0, 11.0, 12.0])
    result = indicator.calculate(
        short_close, short_close, short_close, short_close, np.ones(3)
    )
    # Should return array with NaN for insufficient data
    assert len(result) == 3


def test_pmo_edge_cases():
    """Test PMO edge cases."""
    indicator = PMO()

    # Empty array
    result = indicator.calculate(
        np.array([]), np.array([]), np.array([]), np.array([]), np.array([])
    )
    assert len(result) == 0

    # Insufficient data
    short_close = np.linspace(100, 110, 10)
    result = indicator.calculate(
        short_close, short_close, short_close, short_close, np.ones(10)
    )
    # Should return array with NaN for insufficient data (need 35+20+10 bars)
    assert len(result) == 10


def test_ehlers_cg_edge_cases():
    """Test Ehlers CG edge cases."""
    indicator = EhlersCG()

    # Empty array
    result = indicator.calculate(
        np.array([]), np.array([]), np.array([]), np.array([]), np.array([])
    )
    assert len(result) == 0

    # Insufficient data
    short_close = np.array([10.0, 11.0, 12.0])
    result = indicator.calculate(
        short_close, short_close, short_close, short_close, np.ones(3)
    )
    # Should return array with NaN for insufficient data
    assert len(result) == 3
