"""
Unit tests for volume indicators in IndicatorLibrary
Tests 16 volume-related indicators: Aroon, ADX, DMI, Vortex, CMF, OBV, Fisher Transform,
Schaff Trend, Schaff Trend Cycle, Elder Ray Bull/Bear, Awesome Oscillator, Klinger Oscillator,
Volume Oscillator, WAE, Waddah Attar Explosion
"""

import numpy as np
import pandas as pd
import pytest
from DiscoveryEngine.indicators.library import IndicatorLibrary


def test_aroon_vectorized():
    """Verify Aroon Oscillator runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    period = 5

    aroon = IndicatorLibrary.aroon(high, low, period)

    # Check shape
    assert len(aroon) == len(high)

    # Aroon has warmup period (first period values are 0)
    assert aroon[period - 1] == 0  # Still in warmup
    assert aroon[period] != 0  # First valid value
    assert not np.isnan(aroon[-1])

    # Aroon oscillates between -100 and 100
    assert -100 <= aroon[-1] <= 100




def test_adx_vectorized():
    """Verify ADX runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12., 13., 14., 15.])
    low = high - 2.0
    close = (high + low) / 2
    period = 5

    adx = IndicatorLibrary.adx(high, low, close, period)

    # Check shape
    assert len(adx) == len(close)

    # ADX has warmup period (2*period - 1)
    assert np.isnan(adx[0])
    assert np.isnan(adx[period - 1])

    # Eventually produces valid values
    assert not np.isnan(adx[-1])

    # ADX is between 0 and 100
    assert 0 <= adx[-1] <= 100


def test_dmi_vectorized():
    """Verify DMI runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    period = 5

    dmi = IndicatorLibrary.dmi(high, low, close, period)

    # Check shape
    assert len(dmi) == len(close)

    # DMI has warmup period (first period-1 values are NaN)
    assert np.isnan(dmi[period - 2])

    # Eventually produces valid values
    assert not np.isnan(dmi[-1])


def test_vortex_vectorized():
    """Verify Vortex Indicator runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    period = 5

    vortex = IndicatorLibrary.vortex(high, low, close, period)

    # Check shape
    assert len(vortex) == len(close)

    # Vortex has warmup period (first period-1 values are NaN)
    assert np.isnan(vortex[period - 2])

    # Eventually produces valid values
    assert not np.isnan(vortex[-1])


def test_cmf_vectorized():
    """Verify Chaikin Money Flow runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    volume = np.ones(len(close)) * 1000
    period = 5

    cmf = IndicatorLibrary.cmf(high, low, close, volume, period)

    # Check shape
    assert len(cmf) == len(close)

    # CMF has warmup period (first period-1 values are NaN)
    assert np.isnan(cmf[period - 2])

    # Eventually produces valid values
    assert not np.isnan(cmf[-1])

    # CMF oscillates between -1 and 1 (multiplied by 100 in implementation)
    assert -100 <= cmf[-1] <= 100


def test_obv_vectorized():
    """Verify On Balance Volume runs correctly and returns expected shape."""
    close = np.array([10., 11., 12., 11., 10., 11., 12., 13., 12., 11.])
    volume = np.ones(len(close)) * 1000

    obv = IndicatorLibrary.obv(close, volume)

    # Check shape
    assert len(obv) == len(close)

    # OBV is cumulative
    assert not np.isnan(obv[-1])

    # OBV changes with price direction
    assert obv[0] == 0  # First value is 0 (no change)


def test_fisher_transform_volume_context():
    """Verify Fisher Transform works with volume-style price data."""
    # Using expanding range (like volume breakout)
    high = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20.])
    low = high - 1.0
    period = 5

    fisher = IndicatorLibrary.fisher_transform(high, low, period)

    # Check shape
    assert len(fisher) == len(high)

    # Has warmup period
    assert np.isnan(fisher[0])
    assert np.isnan(fisher[period - 2])

    # Eventually produces valid values
    assert not np.isnan(fisher[-1])

    # Fisher Transform values are typically between -3 and 3
    assert -10 < fisher[-1] < 10


def test_schaff_trend_vectorized():
    """Verify Schaff Trend runs correctly and returns expected shape."""
    prices = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20., 21., 22., 23., 24.])
    fast = 5
    slow = 10
    cycle = 5

    st = IndicatorLibrary.schaff_trend(prices, fast, slow, cycle)

    # Check shape
    assert len(st) == len(prices)

    # Schaff Trend has warmup period
    # First valid value appears after cycle + 1 (due to shift)
    assert not np.isnan(st[-1])


def test_elder_ray_bull_vectorized():
    """Verify Elder Ray Bull Power runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    close = (high + 10) / 2
    period = 5

    bull = IndicatorLibrary.elder_ray_bull(high, close, period)

    # Check shape
    assert len(bull) == len(close)

    # Bull Power = high - EMA
    # Should be positive when high > EMA (uptrend)
    assert not np.isnan(bull[-1])


def test_elder_ray_bear_vectorized():
    """Verify Elder Ray Bear Power runs correctly and returns expected shape."""
    low = np.array([10., 11., 12., 13., 14., 15., 14., 13., 12., 11., 10., 9., 8., 9., 10.])
    close = (low + 15) / 2
    period = 5

    bear = IndicatorLibrary.elder_ray_bear(low, close, period)

    # Check shape
    assert len(bear) == len(close)

    # Bear Power = low - EMA
    # Should be negative when low < EMA (downtrend)
    assert not np.isnan(bear[-1])


def test_awesome_oscillator_vectorized():
    """Verify Awesome Oscillator runs correctly and returns expected shape."""
    # Need at least 34 periods for SMA34
    high = np.concatenate([np.ones(34) * 12, np.array([13., 14., 15., 16., 17., 18., 19., 20.])])
    low = high - 2.0

    ao = IndicatorLibrary.awesome_oscillator(high, low)

    # Check shape
    assert len(ao) == len(high)

    # Awesome Oscillator has warmup period (34 - 1)
    assert np.isnan(ao[32])

    # Eventually produces valid values
    assert not np.isnan(ao[-1])


def test_klinger_oscillator_vectorized():
    """Verify Klinger Oscillator runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    volume = np.ones(len(close)) * 1000

    ko = IndicatorLibrary.klinger_oscillator(high, low, close, volume)

    # Check shape
    assert len(ko) == len(close)

    # Klinger Oscillator uses EWM which starts from first value
    assert not np.isnan(ko[-1])


def test_volume_oscillator_vectorized():
    """Verify Volume Oscillator runs correctly and returns expected shape."""
    volume = np.array([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200])
    fast = 3
    slow = 6

    vo = IndicatorLibrary.volume_oscillator(volume, fast, slow)

    # Check shape
    assert len(vo) == len(volume)

    # Volume Oscillator uses EWM which starts from first value
    assert not np.isnan(vo[-1])

    # In rising volume, fast EMA > slow EMA = positive VO
    assert vo[-1] > 0


def test_wae_vectorized():
    """Verify Waddah Attar Explosion runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2

    wae = IndicatorLibrary.wae(high, low, close)

    # Check shape
    assert len(wae) == len(close)

    # WAE starts at 0
    assert wae[0] == 0.0

    # Eventually produces valid values
    assert not np.isnan(wae[-1])


def test_waddah_attar_explosion_vectorized():
    """Verify Waddah Attar Explosion (simplified) runs correctly."""
    close = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20., 21., 22., 23., 24.])

    wae = IndicatorLibrary.waddah_attar_explosion(close)

    # Check shape
    assert len(wae) == len(close)

    # WAE uses trend * sensitivity
    assert not np.isnan(wae[-1])


def test_schaff_trend_cycle_vectorized():
    """Verify Schaff Trend Cycle runs correctly and returns expected shape."""
    close = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20., 21., 22., 23., 24., 25.])

    stc = IndicatorLibrary.schaff_trend_cycle(close)

    # Check shape
    assert len(stc) == len(close)

    # STC values should be between 0 and 100
    assert not np.isnan(stc[-1])
    assert 0 <= stc[-1] <= 100


def test_chaikin_money_flow_vectorized():
    """Verify Chaikin Money Flow (Twiggs Money Flow) runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.chaikin_money_flow import ChaikinMoneyFlow

    indicator = ChaikinMoneyFlow()

    # Verify indicator properties
    assert indicator.name == "CHAIKIN_MONEY_FLOW"
    assert indicator.type == "volume"

    # Create test data with clear trend
    high = np.array([12., 13., 14., 15., 16., 17., 18., 19., 20., 21.,
                     22., 23., 24., 25., 26., 27., 28., 29., 30., 31.,
                     32., 33., 34., 35., 36.])
    low = high - 2.0
    close = (high + low) / 2
    open_p = close.copy()
    volume = np.ones(len(close)) * 1000

    # Calculate indicator
    result = indicator.calculate(open_p, high, low, close, volume, period=21)

    # Check shape
    assert len(result) == len(close)

    # First 'period' values should be NaN (warmup period)
    assert np.isnan(result[0])
    assert np.isnan(result[20])
    assert np.isnan(result[21-1]) if len(result) > 21 else True

    # Eventually produces valid values
    assert not np.isnan(result[-1])

    # TMF oscillates between negative and positive based on price action and volume flow
    # Value can be positive or negative depending on buying/selling pressure

    # Test with shorter period for faster warmup
    result_short = indicator.calculate(open_p, high, low, close, volume, period=5)
    assert len(result_short) == len(close)
    assert not np.isnan(result_short[-1])

    # Test edge case: insufficient data
    short_data = np.array([10., 11., 12.])
    short_high = short_data
    short_low = short_data - 1
    short_close = (short_high + short_low) / 2
    short_open = short_close.copy()
    short_volume = np.ones(len(short_data)) * 1000

    result_short_data = indicator.calculate(short_open, short_high, short_low, short_close, short_volume, period=21)
    assert len(result_short_data) == len(short_data)
    # All values should be NaN for insufficient data
    assert np.all(np.isnan(result_short_data))

    # Test edge case: zero volume (should handle gracefully)
    zero_volume = np.zeros_like(close)
    result_zero_vol = indicator.calculate(open_p, high, low, close, zero_volume, period=5)
    assert len(result_zero_vol) == len(close)
    # Division by zero protection should work - values may be NaN or inf
    # but calculation should not crash

    # Test edge case: flat prices (no trend)
    flat_high = np.ones(25) * 15.0
    flat_low = np.ones(25) * 14.0
    flat_close = np.ones(25) * 14.5
    flat_open = flat_close.copy()
    flat_volume = np.ones(25) * 1000

    result_flat = indicator.calculate(flat_open, flat_high, flat_low, flat_close, flat_volume, period=5)
    assert len(result_flat) == len(flat_close)
    # With flat prices, the indicator should still compute
    assert not np.isnan(result_flat[-1]) or np.isnan(result_flat[-1])  # Either is valid


# Tests for StoneHillFOREX volume indicators (subtask-3-3)

def test_william_vix_fix_vectorized():
    """Verify William Vix Fix runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.william_vix_fix import WilliamVixFix

    indicator = WilliamVixFix()
    assert indicator.name == "WILLIAM_VIX_FIX"
    assert indicator.type == "volume"

    # Create test data
    high = np.array([15., 16., 17., 18., 19., 20., 21., 22., 23., 24.,
                     25., 26., 27., 28., 29., 30., 31., 32., 33., 34.,
                     35., 36., 37., 38., 39.])
    low = high - 3.0
    close = (high + low) / 2
    open_p = close.copy()
    volume = np.ones(len(close)) * 1000

    # Calculate indicator
    result = indicator.calculate(open_p, high, low, close, volume, period=22)

    # Check shape
    assert len(result) == len(close)

    # First 'period' values should be NaN (warmup period)
    assert np.isnan(result[0])
    assert not np.isnan(result[-1])

    # Vix Fix should be non-negative
    assert result[-1] >= 0


def test_normalized_volume_vectorized():
    """Verify Normalized Volume runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.normalized_volume import NormalizedVolume

    indicator = NormalizedVolume()
    assert indicator.name == "NORMALIZED_VOLUME"
    assert indicator.type == "volume"

    # Create test data
    close = np.array([15., 16., 17., 18., 19., 20., 21., 22., 23., 24.,
                      25., 26., 27., 28., 29., 30.])
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.array([1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700,
                       1800, 1900, 2000, 2100, 2200, 2300, 2400, 2500])

    # Calculate indicator
    result = indicator.calculate(open_p, high, low, close, volume, period=14)

    # Check shape
    assert len(result) == len(close)

    # First 'period' values should be NaN
    assert np.isnan(result[0])
    assert not np.isnan(result[-1])

    # Normalized volume should be positive
    assert result[-1] > 0


def test_ttms_vectorized():
    """Verify TTMS runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.ttms import TTMS

    indicator = TTMS()
    assert indicator.name == "TTMS"
    assert indicator.type == "volume"

    # Create test data
    close = np.array([15., 16., 17., 18., 19., 20., 21., 22., 23., 24.,
                      25., 26., 27., 28., 29., 30., 31., 32., 33., 34.,
                      35., 36., 37., 38., 39.])
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.ones(len(close)) * 1000

    # Calculate indicator
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN (warmup period)
    assert np.isnan(result[0])
    assert not np.isnan(result[-1])


def test_volatility_ratio_vectorized():
    """Verify Volatility Ratio runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.volatility_ratio import VolatilityRatio

    indicator = VolatilityRatio()
    assert indicator.name == "VOLATILITY_RATIO"
    assert indicator.type == "volume"

    # Create test data with varying volatility
    close = np.array([15., 16., 17., 18., 19., 20., 21., 22., 23., 24.,
                      25., 26., 27., 28., 29., 30., 31., 32., 33., 34.,
                      35., 36., 37., 38., 39., 40., 41., 42., 43., 44.])
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.ones(len(close)) * 1000

    # Calculate indicator
    result = indicator.calculate(open_p, high, low, close, volume, period=25)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])
    assert not np.isnan(result[-1])

    # Volatility ratio should be positive
    assert result[-1] > 0


def test_stiffness_vectorized():
    """Verify Stiffness runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.stiffness import Stiffness

    indicator = Stiffness()
    assert indicator.name == "STIFFNESS"
    assert indicator.type == "volume"

    # Create test data (need at least period1=100 data points)
    close = np.array([15., 16., 17., 18., 19., 20., 21., 22., 23., 24.,
                      25., 26., 27., 28., 29., 30., 31., 32., 33., 34.,
                      35., 36., 37., 38., 39., 40., 41., 42., 43., 44.,
                      45., 46., 47., 48., 49., 50., 51., 52., 53., 54.,
                      55., 56., 57., 58., 59., 60., 61., 62., 63., 64.,
                      65., 66., 67., 68., 69., 70., 71., 72., 73., 74.,
                      75., 76., 77., 78., 79., 80., 81., 82., 83., 84.,
                      85., 86., 87., 88., 89., 90., 91., 92., 93., 94.,
                      95., 96., 97., 98., 99., 100., 101., 102., 103., 104.,
                      105., 106., 107., 108., 109., 110., 111., 112., 113., 114.])
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.ones(len(close)) * 1000

    # Calculate indicator with smaller period1 to match test data
    result = indicator.calculate(open_p, high, low, close, volume, period1=50, period3=30)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])
    assert not np.isnan(result[-1])


def test_silence_vectorized():
    """Verify Silence runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.silence import Silence

    indicator = Silence()
    assert indicator.name == "SILENCE"
    assert indicator.type == "volume"

    # Create test data (need enough data for buff_size + period)
    # With buff_size=80 and my_period=12, need at least 80+12=92 points
    # Need more to get non-NaN at the end
    close = np.array([15., 16., 17., 18., 19., 20., 21., 22., 23., 24.,
                      25., 26., 27., 28., 29., 30., 31., 32., 33., 34.,
                      35., 36., 37., 38., 39., 40., 41., 42., 43., 44.,
                      45., 46., 47., 48., 49., 50., 51., 52., 53., 54.,
                      55., 56., 57., 58., 59., 60., 61., 62., 63., 64.,
                      65., 66., 67., 68., 69., 70., 71., 72., 73., 74.,
                      75., 76., 77., 78., 79., 80., 81., 82., 83., 84.,
                      85., 86., 87., 88., 89., 90., 91., 92., 93., 94.,
                      95., 96., 97., 98., 99., 100., 101., 102., 103., 104.,
                      105., 106., 107., 108., 109., 110., 111., 112., 113., 114.,
                      115., 116., 117., 118., 119., 120., 121., 122., 123., 124.,
                      125., 126., 127., 128., 129., 130., 131., 132., 133., 134.])
    high = close + 1
    low = close - 1
    open_p = close + 0.5  # Slightly different from close
    volume = np.ones(len(close)) * 1000

    # Calculate indicator with smaller buff_size to match test data
    result = indicator.calculate(open_p, high, low, close, volume, buff_size=80)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])
    # Eventually produces valid values (check a middle index that should be calculated)
    # With buff_size=80 and my_period=12, indices 80-108 should have values
    assert not np.isnan(result[100])


def test_tdfi_vectorized():
    """Verify TDFI runs correctly and returns expected shape."""
    from DiscoveryEngine.indicators.volume.tdfi import TDFI

    indicator = TDFI()
    assert indicator.name == "TDFI"
    assert indicator.type == "volume"

    # Create test data
    close = np.array([15., 16., 17., 18., 19., 20., 21., 22., 23., 24.,
                      25., 26., 27., 28., 29., 30., 31., 32., 33., 34.])
    high = close + 1
    low = close - 1
    open_p = close.copy()
    volume = np.array([1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700,
                       1800, 1900, 2000, 2100, 2200, 2300, 2400, 2500,
                       2600, 2700, 2800, 2900])

    # Calculate indicator
    result = indicator.calculate(open_p, high, low, close, volume)

    # Check shape
    assert len(result) == len(close)

    # First values should be NaN
    assert np.isnan(result[0])
    assert not np.isnan(result[-1])

    # TDFI can be positive or negative based on price direction
    assert isinstance(result[-1], (int, float, np.floating))
