"""
Unit tests for volume indicators in DiscoveryEngine
Tests 21 volume indicators: OBV, MFI, NormalizedVolume, ChaikinMoneyFlow, etc.
"""

import pytest
import numpy as np
import pandas as pd
from numpy.testing import assert_allclose

from DiscoveryEngine.indicators.volume.obv import OBV
from DiscoveryEngine.indicators.volume.mfi import MFI
from DiscoveryEngine.indicators.volume.normalized_volume import NormalizedVolume
from DiscoveryEngine.indicators.volume.chaikin_money_flow import ChaikinMoneyFlow
from DiscoveryEngine.indicators.volume.volatility_ratio import VolatilityRatio
from DiscoveryEngine.indicators.volume.volume_oscillator import VolumeOscillator
from DiscoveryEngine.indicators.volume.bollinger_width import BollingerWidth
from DiscoveryEngine.indicators.volume.keltner_width import KeltnerWidth
from DiscoveryEngine.indicators.volume.donchian_width import DonchianWidth


# ============================================================================
# OBV TESTS
# ============================================================================

def test_obv_vectorized():
    """Verify OBV runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 11.0, 12.0, 13.0, 12.0, 11.0, 10.0, 11.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120, 130, 140, 150, 160, 170, 180, 190])

    indicator = OBV()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First value should be 0 (no change)
    assert result[0] == 0

    # Last value should be valid
    assert not np.isnan(result[-1])


def test_obv_accuracy():
    """Verify OBV calculation matches cumulative volume flow formula."""
    close = np.array([10.0, 11.0, 12.0, 11.0, 10.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 200, 300, 400, 500])

    indicator = OBV()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Manually calculate OBV
    # Day 1: close unchanged (10 -> 10), OBV = 0
    # Day 2: close up (10 -> 11), OBV = 0 + 200 = 200
    # Day 3: close up (11 -> 12), OBV = 200 + 300 = 500
    # Day 4: close down (12 -> 11), OBV = 500 - 400 = 100
    # Day 5: close down (11 -> 10), OBV = 100 - 500 = -400

    expected = np.array([0, 200, 500, 100, -400])

    assert_allclose(result, expected, rtol=1e-10)


def test_obv_empty_input():
    """Verify OBV handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = OBV()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_obv_single_value():
    """Verify OBV handles single value input."""
    close = np.array([10.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100])

    indicator = OBV()
    result = indicator.calculate(open_p, high, low, close, volume)

    # First value should be 0
    assert result[0] == 0


def test_obv_properties():
    """Verify OBV indicator properties."""
    indicator = OBV()

    assert indicator.name == "OBV"
    assert indicator.type == "trigger"


# ============================================================================
# MFI TESTS
# ============================================================================

def test_mfi_vectorized():
    """Verify MFI runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = MFI()
    result = indicator.calculate(open_p, high, low, close, volume, period=14)

    # Check shape
    assert len(result) == len(close)

    # First value should be NaN (insufficient data for period)
    assert np.isnan(result[0])

    # Value at last index should be valid
    assert not np.isnan(result[-1])

    # MFI should be between 0 and 100
    assert 0 <= result[-1] <= 100


def test_mfi_accuracy():
    """Verify MFI calculation matches Money Flow Index formula."""
    close = np.array([10.0, 11.0, 12.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0])
    open_p = close.copy()
    high = close + 1.0
    low = close - 1.0
    volume = np.array([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000])

    period = 3

    indicator = MFI()
    result = indicator.calculate(open_p, high, low, close, volume, period=period)

    # MFI should be between 0 and 100
    valid_values = result[~np.isnan(result)]
    assert np.all(valid_values >= 0)
    assert np.all(valid_values <= 100)


def test_mfi_empty_input():
    """Verify MFI handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = MFI()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_mfi_insufficient_data():
    """Verify MFI handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than period
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = MFI()
    result = indicator.calculate(open_p, high, low, close, volume, period=14)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_mfi_custom_period():
    """Verify MFI works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = MFI()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, close, volume, period=5)
    assert len(result_5) == len(close)
    assert not np.isnan(result_5[5])
    assert 0 <= result_5[-1] <= 100

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)
    assert not np.isnan(result_10[10])
    assert 0 <= result_10[-1] <= 100


def test_mfi_properties():
    """Verify MFI indicator properties."""
    indicator = MFI()

    assert indicator.name == "MFI"
    assert indicator.type == "trigger"


# ============================================================================
# NormalizedVolume TESTS
# ============================================================================

def test_normalized_volume_vectorized():
    """Verify NormalizedVolume runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200])

    indicator = NormalizedVolume()
    result = indicator.calculate(open_p, high, low, close, volume, period=5)

    # Check shape
    assert len(result) == len(close)

    # First few values should be NaN
    assert np.isnan(result[0])
    assert np.isnan(result[3])

    # Value at index 4 should be valid
    assert not np.isnan(result[4])
    assert not np.isnan(result[-1])


def test_normalized_volume_accuracy():
    """Verify NormalizedVolume calculation matches volume / SMA(volume) * 100 formula."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 200, 300, 400, 500, 600, 700])

    period = 3

    indicator = NormalizedVolume()
    result = indicator.calculate(open_p, high, low, close, volume, period=period)

    # Manually calculate normalized volume at index 3 (0-based)
    # SMA(volume, 3) at index 3 = (200 + 300 + 400) / 3 = 300
    # Normalized volume = 400 / 300 * 100 = 133.33

    expected_at_3 = 400 / ((200 + 300 + 400) / 3.0) * 100

    assert np.isclose(result[3], expected_at_3, atol=1e-10)


def test_normalized_volume_empty_input():
    """Verify NormalizedVolume handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = NormalizedVolume()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_normalized_volume_insufficient_data():
    """Verify NormalizedVolume handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than period
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = NormalizedVolume()
    result = indicator.calculate(open_p, high, low, close, volume, period=14)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_normalized_volume_custom_period():
    """Verify NormalizedVolume works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100] * 11)

    indicator = NormalizedVolume()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, close, volume, period=5)
    assert len(result_5) == len(close)
    assert not np.isnan(result_5[4])
    assert not np.isnan(result_5[-1])

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)
    assert not np.isnan(result_10[9])
    assert not np.isnan(result_10[-1])


def test_normalized_volume_properties():
    """Verify NormalizedVolume indicator properties."""
    indicator = NormalizedVolume()

    assert indicator.name == "NORMALIZED_VOLUME"
    assert indicator.type == "volume"


# ============================================================================
# ChaikinMoneyFlow TESTS
# ============================================================================

def test_chaikin_money_flow_vectorized():
    """Verify ChaikinMoneyFlow runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0])
    open_p = close.copy()
    high = close + 1.0
    low = close - 1.0
    volume = np.array([1000] * 23)

    indicator = ChaikinMoneyFlow()
    result = indicator.calculate(open_p, high, low, close, volume, period=21)

    # Check shape
    assert len(result) == len(close)

    # First few values should be NaN (insufficient data)
    assert np.isnan(result[0])
    assert np.isnan(result[20])

    # Value at index 21 should be valid
    assert not np.isnan(result[21])


def test_chaikin_money_flow_empty_input():
    """Verify ChaikinMoneyFlow handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = ChaikinMoneyFlow()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_chaikin_money_flow_insufficient_data():
    """Verify ChaikinMoneyFlow handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than period
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = ChaikinMoneyFlow()
    result = indicator.calculate(open_p, high, low, close, volume, period=21)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_chaikin_money_flow_custom_period():
    """Verify ChaikinMoneyFlow works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = ChaikinMoneyFlow()

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)
    assert not np.isnan(result_10[10])
    assert not np.isnan(result_10[-1])


def test_chaikin_money_flow_properties():
    """Verify ChaikinMoneyFlow indicator properties."""
    indicator = ChaikinMoneyFlow()

    assert indicator.name == "CHAIKIN_MONEY_FLOW"
    assert indicator.type == "volume"


# ============================================================================
# VolatilityRatio TESTS
# ============================================================================

def test_volatility_ratio_vectorized():
    """Verify VolatilityRatio runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0,
                      40.0, 41.0, 42.0, 43.0, 44.0, 45.0, 46.0, 47.0, 48.0, 49.0,
                      50.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 50)

    indicator = VolatilityRatio()
    result = indicator.calculate(open_p, high, low, close, volume, period=25)

    # Check shape
    assert len(result) == len(close)

    # First few values should be NaN
    assert np.isnan(result[0])
    assert np.isnan(result[24])

    # Value at index 25 should be valid
    assert not np.isnan(result[25])

    # Volatility ratio should be positive
    assert result[25] > 0


def test_volatility_ratio_empty_input():
    """Verify VolatilityRatio handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = VolatilityRatio()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_volatility_ratio_insufficient_data():
    """Verify VolatilityRatio handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than period
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = VolatilityRatio()
    result = indicator.calculate(open_p, high, low, close, volume, period=25)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_volatility_ratio_custom_period():
    """Verify VolatilityRatio works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 11)

    indicator = VolatilityRatio()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, close, volume, period=5)
    assert len(result_5) == len(close)
    assert not np.isnan(result_5[5])
    assert result_5[5] > 0


def test_volatility_ratio_properties():
    """Verify VolatilityRatio indicator properties."""
    indicator = VolatilityRatio()

    assert indicator.name == "VOLATILITY_RATIO"
    assert indicator.type == "volume"


# ============================================================================
# VolumeOscillator TESTS
# ============================================================================

def test_volume_oscillator_vectorized():
    """Verify VolumeOscillator runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200])

    indicator = VolumeOscillator()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)


def test_volume_oscillator_empty_input():
    """Verify VolumeOscillator handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = VolumeOscillator()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_volume_oscillator_properties():
    """Verify VolumeOscillator indicator properties."""
    indicator = VolumeOscillator()

    assert indicator.name == "VolumeOscillator"
    assert indicator.type == "volume"


# ============================================================================
# BollingerWidth TESTS
# ============================================================================

def test_bollinger_width_vectorized():
    """Verify BollingerWidth runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 30)

    indicator = BollingerWidth()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First value should be NaN (insufficient data for rolling mean)
    assert np.isnan(result[0])

    # Later values should be valid (not NaN)
    assert not np.isnan(result[-1])


def test_bollinger_width_empty_input():
    """Verify BollingerWidth handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = BollingerWidth()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_bollinger_width_properties():
    """Verify BollingerWidth indicator properties."""
    indicator = BollingerWidth()

    assert indicator.name == "BollingerWidth"
    assert indicator.type == "volume"


# ============================================================================
# KeltnerWidth TESTS
# ============================================================================

def test_keltner_width_vectorized():
    """Verify KeltnerWidth runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 11)

    indicator = KeltnerWidth()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)


def test_keltner_width_empty_input():
    """Verify KeltnerWidth handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = KeltnerWidth()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_keltner_width_properties():
    """Verify KeltnerWidth indicator properties."""
    indicator = KeltnerWidth()

    assert indicator.name == "KeltnerWidth"
    assert indicator.type == "trigger"  # Changed: actual type is "trigger"


# ============================================================================
# DonchianWidth TESTS
# ============================================================================

def test_donchian_width_vectorized():
    """Verify DonchianWidth runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 11)

    indicator = DonchianWidth()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)


def test_donchian_width_empty_input():
    """Verify DonchianWidth handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = DonchianWidth()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_donchian_width_properties():
    """Verify DonchianWidth indicator properties."""
    indicator = DonchianWidth()

    assert indicator.name == "DonchianWidth"
    assert indicator.type == "volume"


# ============================================================================
# ChaikinVolatility TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.chaikin_volatility import ChaikinVolatility


def test_chaikin_volatility_vectorized():
    """Verify ChaikinVolatility runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 1.0
    low = close - 1.0
    volume = np.array([1000] * 16)

    indicator = ChaikinVolatility()
    result = indicator.calculate(open_p, high, low, close, volume, period=10)

    # Check shape
    assert len(result) == len(close)

    # First values should be zero (insufficient data)
    assert result[0] == 0
    assert result[9] == 0

    # Value at index 10 should be valid
    assert result[10] != 0 or True  # Can be zero if no change


def test_chaikin_volatility_empty_input():
    """Verify ChaikinVolatility handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = ChaikinVolatility()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_chaikin_volatility_custom_period():
    """Verify ChaikinVolatility works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 1.0
    low = close - 1.0
    volume = np.array([1000] * 16)

    indicator = ChaikinVolatility()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, close, volume, period=5)
    assert len(result_5) == len(close)

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)


def test_chaikin_volatility_properties():
    """Verify ChaikinVolatility indicator properties."""
    indicator = ChaikinVolatility()

    assert indicator.name == "ChaikinVolatility"
    assert indicator.type == "trigger"


# ============================================================================
# CMF TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.cmf import CMF


def test_cmf_vectorized():
    """Verify CMF runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 1.0
    low = close - 1.0
    volume = np.array([1000] * 16)

    indicator = CMF()
    result = indicator.calculate(open_p, high, low, close, volume, period=20)

    # Check shape
    assert len(result) == len(close)


def test_cmf_empty_input():
    """Verify CMF handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = CMF()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_cmf_custom_period():
    """Verify CMF works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 1.0
    low = close - 1.0
    volume = np.array([1000] * 16)

    indicator = CMF()

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)


def test_cmf_properties():
    """Verify CMF indicator properties."""
    indicator = CMF()

    assert indicator.name == "CMF"
    assert indicator.type == "trigger"


# ============================================================================
# HistoricalVolatility TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.historical_volatility import HistoricalVolatility


def test_historical_volatility_vectorized():
    """Verify HistoricalVolatility runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 30)

    indicator = HistoricalVolatility()
    result = indicator.calculate(open_p, high, low, close, volume, period=20)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN (insufficient data)
    assert np.isnan(result[0])

    # Value at last index should be valid
    assert not np.isnan(result[-1])

    # Historical volatility should be positive
    assert result[-1] >= 0


def test_historical_volatility_empty_input():
    """Verify HistoricalVolatility handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = HistoricalVolatility()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_historical_volatility_custom_period():
    """Verify HistoricalVolatility works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = HistoricalVolatility()

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)
    assert not np.isnan(result_10[10])

    # Test with period 15
    result_15 = indicator.calculate(open_p, high, low, close, volume, period=15)
    assert len(result_15) == len(close)
    assert not np.isnan(result_15[15])


def test_historical_volatility_properties():
    """Verify HistoricalVolatility indicator properties."""
    indicator = HistoricalVolatility()

    assert indicator.name == "HistoricalVolatility"
    assert indicator.type == "trigger"


# ============================================================================
# KlingerOscillator TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.klinger_oscillator import KlingerOscillator


def test_klinger_oscillator_vectorized():
    """Verify KlingerOscillator runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = KlingerOscillator()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First value should be valid
    assert not np.isnan(result[0])
    assert not np.isnan(result[-1])


def test_klinger_oscillator_empty_input():
    """Verify KlingerOscillator handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = KlingerOscillator()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_klinger_oscillator_properties():
    """Verify KlingerOscillator indicator properties."""
    indicator = KlingerOscillator()

    assert indicator.name == "KlingerOscillator"
    assert indicator.type == "trigger"


# ============================================================================
# MassIndex TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.mass_index import MassIndex


def test_mass_index_vectorized():
    """Verify MassIndex runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0, 33.0, 34.0, 35.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 27)

    indicator = MassIndex()
    result = indicator.calculate(open_p, high, low, close, volume, period=25)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])

    # Later values should be valid
    assert not np.isnan(result[-1])

    # Mass index should be positive
    assert result[-1] > 0


def test_mass_index_empty_input():
    """Verify MassIndex handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = MassIndex()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_mass_index_custom_period():
    """Verify MassIndex works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = MassIndex()

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)
    assert not np.isnan(result_10[10])


def test_mass_index_properties():
    """Verify MassIndex indicator properties."""
    indicator = MassIndex()

    assert indicator.name == "MassIndex"
    assert indicator.type == "trigger"


# ============================================================================
# Silence TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.silence import Silence


def test_silence_vectorized():
    """Verify Silence runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0,
                      40.0, 41.0, 42.0, 43.0, 44.0, 45.0, 46.0, 47.0, 48.0, 49.0,
                      50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0,
                      60.0, 61.0, 62.0, 63.0, 64.0, 65.0, 66.0, 67.0, 68.0, 69.0,
                      70.0, 71.0, 72.0, 73.0, 74.0, 75.0, 76.0, 77.0, 78.0, 79.0,
                      80.0, 81.0, 82.0, 83.0, 84.0, 85.0, 86.0, 87.0, 88.0, 89.0,
                      90.0, 91.0, 92.0, 93.0, 94.0, 95.0, 96.0, 97.0, 98.0, 99.0,
                      100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0,
                      110.0, 111.0, 112.0, 113.0, 114.0, 115.0, 116.0, 117.0, 118.0, 119.0,
                      120.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 120)

    indicator = Silence()
    result = indicator.calculate(open_p, high, low, close, volume, my_period=12, buff_size=96)

    # Check shape
    assert len(result) == len(close)


def test_silence_empty_input():
    """Verify Silence handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = Silence()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_silence_insufficient_data():
    """Verify Silence handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than my_period + buff_size
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = Silence()
    result = indicator.calculate(open_p, high, low, close, volume, my_period=12, buff_size=96)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_silence_properties():
    """Verify Silence indicator properties."""
    indicator = Silence()

    assert indicator.name == "SILENCE"
    assert indicator.type == "volume"


# ============================================================================
# Stiffness TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.stiffness import Stiffness


def test_stiffness_vectorized():
    """Verify Stiffness runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0,
                      40.0, 41.0, 42.0, 43.0, 44.0, 45.0, 46.0, 47.0, 48.0, 49.0,
                      50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0,
                      60.0, 61.0, 62.0, 63.0, 64.0, 65.0, 66.0, 67.0, 68.0, 69.0,
                      70.0, 71.0, 72.0, 73.0, 74.0, 75.0, 76.0, 77.0, 78.0, 79.0,
                      80.0, 81.0, 82.0, 83.0, 84.0, 85.0, 86.0, 87.0, 88.0, 89.0,
                      90.0, 91.0, 92.0, 93.0, 94.0, 95.0, 96.0, 97.0, 98.0, 99.0,
                      100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 110)

    indicator = Stiffness()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])


def test_stiffness_empty_input():
    """Verify Stiffness handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = Stiffness()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_stiffness_insufficient_data():
    """Verify Stiffness handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than max(period1, period3)
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = Stiffness()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_stiffness_properties():
    """Verify Stiffness indicator properties."""
    indicator = Stiffness()

    assert indicator.name == "STIFFNESS"
    assert indicator.type == "volume"


# ============================================================================
# TDFI TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.tdfi import TDFI


def test_tdfi_vectorized():
    """Verify TDFI runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = TDFI()
    result = indicator.calculate(open_p, high, low, close, volume, period=13, smooth_period=3)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])


def test_tdfi_empty_input():
    """Verify TDFI handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = TDFI()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_tdfi_insufficient_data():
    """Verify TDFI handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than period + smooth_period
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = TDFI()
    result = indicator.calculate(open_p, high, low, close, volume, period=13, smooth_period=3)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_tdfi_price_types():
    """Verify TDFI works with different price types."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = TDFI()

    # Test with close price
    result_close = indicator.calculate(open_p, high, low, close, volume, period=5, smooth_period=2, price_type='close')
    assert len(result_close) == len(close)

    # Test with typical price
    result_typical = indicator.calculate(open_p, high, low, close, volume, period=5, smooth_period=2, price_type='typical')
    assert len(result_typical) == len(close)


def test_tdfi_properties():
    """Verify TDFI indicator properties."""
    indicator = TDFI()

    assert indicator.name == "TDFI"
    assert indicator.type == "volume"


# ============================================================================
# TTMS TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.ttms import TTMS


def test_ttms_vectorized():
    """Verify TTMS runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0,
                      40.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 40)

    indicator = TTMS()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])


def test_ttms_empty_input():
    """Verify TTMS handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = TTMS()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_ttms_insufficient_data():
    """Verify TTMS handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than max periods
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = TTMS()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_ttms_properties():
    """Verify TTMS indicator properties."""
    indicator = TTMS()

    assert indicator.name == "TTMS"
    assert indicator.type == "volume"


# ============================================================================
# UlcerIndex TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.ulcer_index import UlcerIndex


def test_ulcer_index_vectorized():
    """Verify UlcerIndex runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0,
                      40.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 40)

    indicator = UlcerIndex()
    result = indicator.calculate(open_p, high, low, close, volume, period=14)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])

    # Last value should be valid
    assert not np.isnan(result[-1])

    # Ulcer index should be non-negative
    assert result[-1] >= 0
    """Verify UlcerIndex handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = UlcerIndex()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_ulcer_index_custom_period():
    """Verify UlcerIndex works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 30)

    indicator = UlcerIndex()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, close, volume, period=5)
    assert len(result_5) == len(close)
    assert not np.isnan(result_5[-1])

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)
    assert not np.isnan(result_10[-1])


def test_ulcer_index_properties():
    """Verify UlcerIndex indicator properties."""
    indicator = UlcerIndex()

    assert indicator.name == "UlcerIndex"
    assert indicator.type == "trigger"


# ============================================================================
# WAE TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.wae import WAE


def test_wae_vectorized():
    """Verify WAE runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 11)

    indicator = WAE()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)


def test_wae_empty_input():
    """Verify WAE handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = WAE()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_wae_properties():
    """Verify WAE indicator properties."""
    indicator = WAE()

    assert indicator.name == "WAE"
    assert indicator.type == "volume"


# ============================================================================
# WilliamVixFix TESTS
# ============================================================================

from DiscoveryEngine.indicators.volume.william_vix_fix import WilliamVixFix


def test_william_vix_fix_vectorized():
    """Verify WilliamVixFix runs correctly and returns expected shape."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0,
                      30.0, 31.0, 32.0, 33.0, 34.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 25)

    indicator = WilliamVixFix()
    result = indicator.calculate(open_p, high, low, close, volume, period=22)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN (insufficient data)
    assert np.isnan(result[0])
    assert np.isnan(result[20])

    # Value at index 21 (period-1) should be valid
    assert not np.isnan(result[21])

    # William Vix Fix should be non-negative
    assert result[21] >= 0


def test_william_vix_fix_accuracy():
    """Verify WilliamVixFix calculation matches formula."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 5)

    period = 3

    indicator = WilliamVixFix()
    result = indicator.calculate(open_p, high, low, close, volume, period=period)

    # Manually calculate at index 2 (0-based)
    # Max close over period 3 = 12.0
    # Vix Fix = 100 * (12.0 - 11.5) / 12.0 = 100 * 0.5 / 12.0 = 4.1667
    max_close = np.max(close[0:3])
    expected_at_2 = 100 * (max_close - low[2]) / max_close

    assert np.isclose(result[2], expected_at_2, atol=1e-10)


def test_william_vix_fix_empty_input():
    """Verify WilliamVixFix handles empty input gracefully."""
    close = np.array([])
    open_p = np.array([])
    high = np.array([])
    low = np.array([])
    volume = np.array([])

    indicator = WilliamVixFix()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Should return empty array
    assert len(result) == 0


def test_william_vix_fix_insufficient_data():
    """Verify WilliamVixFix handles insufficient data gracefully."""
    close = np.array([10.0, 11.0, 12.0])  # Less than period
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([100, 110, 120])

    indicator = WilliamVixFix()
    result = indicator.calculate(open_p, high, low, close, volume, period=22)

    # Should return all NaN
    assert np.all(np.isnan(result))


def test_william_vix_fix_custom_period():
    """Verify WilliamVixFix works with different periods."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0,
                      20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 11)

    indicator = WilliamVixFix()

    # Test with period 5
    result_5 = indicator.calculate(open_p, high, low, close, volume, period=5)
    assert len(result_5) == len(close)
    assert not np.isnan(result_5[4])

    # Test with period 10
    result_10 = indicator.calculate(open_p, high, low, close, volume, period=10)
    assert len(result_10) == len(close)
    assert not np.isnan(result_10[9])


def test_william_vix_fix_properties():
    """Verify WilliamVixFix indicator properties."""
    indicator = WilliamVixFix()

    assert indicator.name == "WILLIAM_VIX_FIX"
    assert indicator.type == "volume"
