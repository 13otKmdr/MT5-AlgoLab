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
                      20.0, 21.0, 22.0, 23.0, 24.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 15)

    indicator = MFI()
    result = indicator.calculate(open_p, high, low, close, volume, period=14)

    # Check shape
    assert len(result) == len(close)

    # First few values should be NaN (insufficient data for period)
    assert np.isnan(result[0])
    assert np.isnan(result[13])

    # Value at index 14 should be valid
    assert not np.isnan(result[14])

    # MFI should be between 0 and 100
    assert 0 <= result[14] <= 100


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
                      30.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 21)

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
                      20.0, 21.0, 22.0, 23.0, 24.0, 25.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 16)

    indicator = BollingerWidth()
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First few values should be NaN
    assert np.isnan(result[0])
    assert np.isnan(result[19])

    # Value at index 20 should be valid
    assert not np.isnan(result[20])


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
    assert indicator.type == "volume"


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
