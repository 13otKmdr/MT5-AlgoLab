#!/usr/bin/env python
"""Run volatility indicator tests manually"""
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

def test_atr_vectorized():
    """Verify ATR runs correctly and returns valid values."""
    high = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0, 10.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0, 9.0])
    close = np.array([9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 13.5, 12.5, 11.5, 10.5, 9.5])
    period = 5

    atr = IndicatorLibrary.atr(high, low, close, period)
    assert len(atr) == len(close)
    assert np.isnan(atr[0])
    assert np.isnan(atr[3])
    assert not np.isnan(atr[4])
    assert not np.isnan(atr[5:]).any(), "ATR produced NaNs in valid region"
    assert atr[5] > 0
    print("✓ test_atr_vectorized passed")

def test_bb_width_vectorized():
    """Verify Bollinger Bands Width runs correctly."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                       11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    period = 10

    bbw = IndicatorLibrary.bb_width(prices, period)
    assert len(bbw) == len(prices)
    assert np.isnan(bbw[0])
    assert np.isnan(bbw[8])
    assert not np.isnan(bbw[9])
    assert not np.isnan(bbw[10:]).any(), "BB Width produced NaNs in valid region"
    assert bbw[10] > 0
    print("✓ test_bb_width_vectorized passed")

def test_keltner_width_vectorized():
    """Verify Keltner Channel Width runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0,
                      10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    period = 10

    kw = IndicatorLibrary.keltner_width(high, low, close, period)
    assert len(kw) == len(close)
    assert np.isnan(kw[0])
    assert np.isnan(kw[8])
    assert not np.isnan(kw[9])
    assert not np.isnan(kw[10:]).any(), "Keltner Width produced NaNs in valid region"
    assert kw[10] > 0
    print("✓ test_keltner_width_vectorized passed")

def test_chaikin_volatility_vectorized():
    """Verify Chaikin Volatility runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5

    cv = IndicatorLibrary.chaikin_volatility(high, low, period)
    assert len(cv) == len(high)
    assert cv[0] == 0.0
    assert cv[4] == 0.0
    assert not np.isnan(cv[5])
    assert isinstance(cv[-1], (float, np.floating))
    print("✓ test_chaikin_volatility_vectorized passed")

def test_historical_volatility_vectorized():
    """Verify Historical Volatility runs correctly."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0,
                       10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    period = 10

    hv = IndicatorLibrary.historical_volatility(prices, period)
    assert len(hv) == len(prices)
    assert np.isnan(hv[0])
    assert np.isnan(hv[8])
    assert not np.isnan(hv[9])
    assert not np.isnan(hv[10:]).any(), "Historical Volatility produced NaNs in valid region"
    assert hv[10] > 0
    print("✓ test_historical_volatility_vectorized passed")

def test_ulcer_index_vectorized():
    """Verify Ulcer Index runs correctly."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0,
                       10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0,
                       21.0, 22.0, 23.0, 24.0, 25.0])
    period = 10

    ui = IndicatorLibrary.ulcer_index(prices, period)
    assert len(ui) == len(prices)
    # Ulcer Index uses two rolling windows (max then mean), so first valid is at 2*period-2
    assert np.isnan(ui[0])
    assert np.isnan(ui[17])
    assert not np.isnan(ui[18])
    assert not np.isnan(ui[19:]).any(), "Ulcer Index produced NaNs in valid region"
    assert ui[19] >= 0
    print("✓ test_ulcer_index_vectorized passed")

def test_mass_index_vectorized():
    """Verify Mass Index runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0,
                     21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0,
                    19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0])
    period = 10

    mi = IndicatorLibrary.mass_index(high, low, period)
    assert len(mi) == len(high)
    assert np.isnan(mi[0])
    assert np.isnan(mi[8])
    assert not np.isnan(mi[9])
    assert not np.isnan(mi[10:]).any(), "Mass Index produced NaNs in valid region"
    assert mi[10] > 0
    print("✓ test_mass_index_vectorized passed")

def test_donchian_width_vectorized():
    """Verify Donchian Channel Width runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 10

    dw = IndicatorLibrary.donchian_width(high, low, period)
    assert len(dw) == len(high)
    assert np.isnan(dw[0])
    assert np.isnan(dw[8])
    assert not np.isnan(dw[9])
    assert not np.isnan(dw[10:]).any(), "Donchian Width produced NaNs in valid region"
    assert dw[10] > 0
    print("✓ test_donchian_width_vectorized passed")

if __name__ == '__main__':
    tests = [
        ("test_atr_vectorized", test_atr_vectorized),
        ("test_bb_width_vectorized", test_bb_width_vectorized),
        ("test_keltner_width_vectorized", test_keltner_width_vectorized),
        ("test_chaikin_volatility_vectorized", test_chaikin_volatility_vectorized),
        ("test_historical_volatility_vectorized", test_historical_volatility_vectorized),
        ("test_ulcer_index_vectorized", test_ulcer_index_vectorized),
        ("test_mass_index_vectorized", test_mass_index_vectorized),
        ("test_donchian_width_vectorized", test_donchian_width_vectorized),
    ]

    for test_name, test_func in tests:
        try:
            test_func()
        except AssertionError as e:
            print(f"\n✗ {test_name} failed: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
        except Exception as e:
            print(f"\n✗ {test_name} error: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    print("\n✓ All 8 tests passed!")
