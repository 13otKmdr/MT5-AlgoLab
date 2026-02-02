#!/usr/bin/env python
"""Run volume indicator tests manually"""
import sys
import os

# Add user site-packages to path
user_site = os.path.expanduser(r'~\AppData\Roaming\Python\Python311\site-packages')
if os.path.exists(user_site):
    sys.path.insert(0, user_site)

sys.path.insert(0, '.')

import numpy as np
import pandas as pd
from DiscoveryEngine.indicators.library import IndicatorLibrary


def test_aroon_vectorized():
    """Verify Aroon Oscillator runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    period = 5

    aroon = IndicatorLibrary.aroon(high, low, period)
    assert len(aroon) == len(high)
    assert aroon[period - 1] == 0  # Still in warmup
    assert aroon[period] != 0  # First valid value
    assert not np.isnan(aroon[-1])
    assert -100 <= aroon[-1] <= 100
    print("✓ test_aroon_vectorized passed")


def test_adx_vectorized():
    """Verify ADX runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12., 13., 14., 15.])
    low = high - 2.0
    close = (high + low) / 2
    period = 5

    adx = IndicatorLibrary.adx(high, low, close, period)
    assert len(adx) == len(close)
    assert np.isnan(adx[0])
    assert np.isnan(adx[period - 1])
    assert not np.isnan(adx[-1])
    assert 0 <= adx[-1] <= 100
    print("✓ test_adx_vectorized passed")


def test_dmi_vectorized():
    """Verify DMI runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    period = 5

    dmi = IndicatorLibrary.dmi(high, low, close, period)
    assert len(dmi) == len(close)
    assert np.isnan(dmi[period - 2])
    assert not np.isnan(dmi[-1])
    print("✓ test_dmi_vectorized passed")


def test_vortex_vectorized():
    """Verify Vortex Indicator runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    period = 5

    vortex = IndicatorLibrary.vortex(high, low, close, period)
    assert len(vortex) == len(close)
    assert np.isnan(vortex[period - 2])
    assert not np.isnan(vortex[-1])
    print("✓ test_vortex_vectorized passed")


def test_cmf_vectorized():
    """Verify Chaikin Money Flow runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    volume = np.ones(len(close)) * 1000
    period = 5

    cmf = IndicatorLibrary.cmf(high, low, close, volume, period)
    assert len(cmf) == len(close)
    assert np.isnan(cmf[period - 2])
    assert not np.isnan(cmf[-1])
    assert -100 <= cmf[-1] <= 100
    print("✓ test_cmf_vectorized passed")


def test_obv_vectorized():
    """Verify On Balance Volume runs correctly and returns expected shape."""
    close = np.array([10., 11., 12., 11., 10., 11., 12., 13., 12., 11.])
    volume = np.ones(len(close)) * 1000

    obv = IndicatorLibrary.obv(close, volume)
    assert len(obv) == len(close)
    assert obv[0] == 0  # First value is 0 (no change)
    assert not np.isnan(obv[-1])
    print("✓ test_obv_vectorized passed")


def test_fisher_transform_volume_context():
    """Verify Fisher Transform works with volume-style price data."""
    high = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20.])
    low = high - 1.0
    period = 5

    fisher = IndicatorLibrary.fisher_transform(high, low, period)
    assert len(fisher) == len(high)
    assert np.isnan(fisher[0])
    assert np.isnan(fisher[period - 2])
    assert not np.isnan(fisher[-1])
    assert -10 < fisher[-1] < 10
    print("✓ test_fisher_transform_volume_context passed")


def test_schaff_trend_vectorized():
    """Verify Schaff Trend runs correctly and returns expected shape."""
    prices = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20., 21., 22., 23., 24.])
    fast = 5
    slow = 10
    cycle = 5

    st = IndicatorLibrary.schaff_trend(prices, fast, slow, cycle)
    assert len(st) == len(prices)
    assert not np.isnan(st[-1])
    print("✓ test_schaff_trend_vectorized passed")


def test_elder_ray_bull_vectorized():
    """Verify Elder Ray Bull Power runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    close = (high + 10) / 2
    period = 5

    bull = IndicatorLibrary.elder_ray_bull(high, close, period)
    assert len(bull) == len(close)
    assert not np.isnan(bull[-1])
    print("✓ test_elder_ray_bull_vectorized passed")


def test_elder_ray_bear_vectorized():
    """Verify Elder Ray Bear Power runs correctly and returns expected shape."""
    low = np.array([10., 11., 12., 13., 14., 15., 14., 13., 12., 11., 10., 9., 8., 9., 10.])
    close = (low + 15) / 2
    period = 5

    bear = IndicatorLibrary.elder_ray_bear(low, close, period)
    assert len(bear) == len(close)
    assert not np.isnan(bear[-1])
    print("✓ test_elder_ray_bear_vectorized passed")


def test_awesome_oscillator_vectorized():
    """Verify Awesome Oscillator runs correctly and returns expected shape."""
    # Need at least 34 periods for SMA34
    high = np.concatenate([np.ones(34) * 12, np.array([13., 14., 15., 16., 17., 18., 19., 20.])])
    low = high - 2.0

    ao = IndicatorLibrary.awesome_oscillator(high, low)
    assert len(ao) == len(high)
    assert np.isnan(ao[32])
    assert not np.isnan(ao[-1])
    print("✓ test_awesome_oscillator_vectorized passed")


def test_klinger_oscillator_vectorized():
    """Verify Klinger Oscillator runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2
    volume = np.ones(len(close)) * 1000

    ko = IndicatorLibrary.klinger_oscillator(high, low, close, volume)
    assert len(ko) == len(close)
    assert not np.isnan(ko[-1])
    print("✓ test_klinger_oscillator_vectorized passed")


def test_volume_oscillator_vectorized():
    """Verify Volume Oscillator runs correctly and returns expected shape."""
    volume = np.array([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1200])
    fast = 3
    slow = 6

    vo = IndicatorLibrary.volume_oscillator(volume, fast, slow)
    assert len(vo) == len(volume)
    assert not np.isnan(vo[-1])
    assert vo[-1] > 0
    print("✓ test_volume_oscillator_vectorized passed")


def test_wae_vectorized():
    """Verify Waddah Attar Explosion runs correctly and returns expected shape."""
    high = np.array([12., 13., 14., 15., 16., 17., 16., 15., 14., 13., 12., 11., 10., 11., 12.])
    low = high - 2.0
    close = (high + low) / 2

    wae = IndicatorLibrary.wae(high, low, close)
    assert len(wae) == len(close)
    assert wae[0] == 0.0
    assert not np.isnan(wae[-1])
    print("✓ test_wae_vectorized passed")


def test_waddah_attar_explosion_vectorized():
    """Verify Waddah Attar Explosion (simplified) runs correctly."""
    close = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20., 21., 22., 23., 24.])

    wae = IndicatorLibrary.waddah_attar_explosion(close)
    assert len(wae) == len(close)
    assert not np.isnan(wae[-1])
    print("✓ test_waddah_attar_explosion_vectorized passed")


def test_schaff_trend_cycle_vectorized():
    """Verify Schaff Trend Cycle runs correctly and returns expected shape."""
    close = np.array([10., 11., 12., 13., 14., 15., 16., 17., 18., 19., 20., 21., 22., 23., 24., 25.])

    stc = IndicatorLibrary.schaff_trend_cycle(close)
    assert len(stc) == len(close)
    assert not np.isnan(stc[-1])
    assert 0 <= stc[-1] <= 100
    print("✓ test_schaff_trend_cycle_vectorized passed")


if __name__ == "__main__":
    print("Running volume indicator tests...\n")

    tests = [
        test_aroon_vectorized,
        test_adx_vectorized,
        test_dmi_vectorized,
        test_vortex_vectorized,
        test_cmf_vectorized,
        test_obv_vectorized,
        test_fisher_transform_volume_context,
        test_schaff_trend_vectorized,
        test_elder_ray_bull_vectorized,
        test_elder_ray_bear_vectorized,
        test_awesome_oscillator_vectorized,
        test_klinger_oscillator_vectorized,
        test_volume_oscillator_vectorized,
        test_wae_vectorized,
        test_waddah_attar_explosion_vectorized,
        test_schaff_trend_cycle_vectorized,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} failed: {e}")
            failed += 1

    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed out of {passed + failed} tests")
    print(f"{'='*60}")

    if failed > 0:
        sys.exit(1)
