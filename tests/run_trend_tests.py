"""
Simple test runner for trend indicators when pytest is not available
"""
import sys
import traceback
import os

# Add execution directory to path
sys.path.insert(0, 'execution')

# Add user site-packages to path for pytest and other dependencies
user_site = os.path.expanduser('~\\AppData\\Roaming\\Python\\Python311\\site-packages')
if os.path.exists(user_site) and user_site not in sys.path:
    sys.path.append(user_site)

from DiscoveryEngine.indicators.library import IndicatorLibrary
import numpy as np
import pandas as pd

def test_indicator(name, test_func):
    """Run a single test and report results"""
    try:
        test_func()
        print(f"✓ {name}")
        return True
    except Exception as e:
        print(f"✗ {name}: {str(e)}")
        traceback.print_exc()
        return False

def test_alma():
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5
    alma = IndicatorLibrary.alma(prices, period)
    assert len(alma) == len(prices)
    assert alma[0] == 0.0  # ALMA initializes with zeros
    assert alma[3] == 0.0
    assert alma[4] > 0.0  # First valid value at period-1
    assert not np.isnan(alma[-1])
    assert 8.0 < alma[-1] < 10.0

def test_jma():
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5
    jma = IndicatorLibrary.jma(prices, period)
    assert len(jma) == len(prices)
    assert not np.isnan(jma[0])
    assert not np.isnan(jma[-1])
    assert jma[-1] > 5.0

def test_tema():
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5
    tema = IndicatorLibrary.tema(prices, period)
    assert len(tema) == len(prices)
    assert not np.isnan(tema[0])
    assert not np.isnan(tema[-1])
    assert tema[-1] > 7.0

def test_dema():
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5
    dema = IndicatorLibrary.dema(prices, period)
    assert len(dema) == len(prices)
    assert not np.isnan(dema[0])
    assert not np.isnan(dema[-1])
    assert dema[-1] > 7.0

def test_kama():
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0])
    period = 5
    kama = IndicatorLibrary.kama(prices, period)
    assert len(kama) == len(prices)
    assert not np.isnan(kama[0])
    assert not np.isnan(kama[-1])
    assert 10.0 < kama[-1] < 15.0

def test_hull_ma():
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 4
    hma = IndicatorLibrary.hull_ma(prices, period)
    assert len(hma) == len(prices)
    assert np.isnan(hma[0])
    assert np.isnan(hma[3])
    assert not np.isnan(hma[4])
    assert not np.isnan(hma[-1])
    assert 9.0 < hma[-1] < 11.0

def test_zlema():
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5
    zlema = IndicatorLibrary.zlema(prices, period)
    assert len(zlema) == len(prices)
    assert not np.isnan(zlema[0])
    assert not np.isnan(zlema[-1])
    assert zlema[-1] > 6.0

def test_t3():
    prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
    period = 5
    t3 = IndicatorLibrary.t3(prices, period)
    assert len(t3) == len(prices)
    assert not np.isnan(t3[0])
    assert not np.isnan(t3[-1])
    assert 5.0 < t3[-1] < 10.0

def test_vwma():
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    volume = np.array([100, 150, 120, 180, 200, 160, 140, 190, 170, 130])
    period = 4
    vwma = IndicatorLibrary.vwma(prices, volume, period)
    assert len(vwma) == len(prices)
    assert np.isnan(vwma[0])
    assert np.isnan(vwma[2])
    assert not np.isnan(vwma[3])
    assert not np.isnan(vwma[-1])
    assert 14.0 < vwma[-1] < 20.0

def test_smma():
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5
    smma = IndicatorLibrary.smma(prices, period)
    assert len(smma) == len(prices)
    assert smma[0] == 0.0  # SMMA initializes with zeros
    assert smma[3] == 0.0
    assert smma[4] > 0.0  # First valid value at period-1
    assert not np.isnan(smma[-1])
    assert 14.0 < smma[-1] < 19.0

def test_ema():
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5
    ema = IndicatorLibrary.ema(prices, period)
    assert len(ema) == len(prices)
    assert not np.isnan(ema[0])
    assert not np.isnan(ema[-1])
    assert 14.0 < ema[-1] < 19.0

def test_sma():
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5
    sma = IndicatorLibrary.sma(prices, period)
    assert len(sma) == len(prices)
    assert np.isnan(sma[0])
    assert np.isnan(sma[3])
    assert not np.isnan(sma[4])
    assert not np.isnan(sma[-1])
    assert np.isclose(sma[-1], np.mean(prices[-5:]))

if __name__ == "__main__":
    print("Running Trend Indicator Tests...")
    print("=" * 60)

    tests = [
        ("ALMA vectorized", test_alma),
        ("JMA vectorized", test_jma),
        ("TEMA vectorized", test_tema),
        ("DEMA vectorized", test_dema),
        ("KAMA vectorized", test_kama),
        ("Hull MA vectorized", test_hull_ma),
        ("ZLEMA vectorized", test_zlema),
        ("T3 vectorized", test_t3),
        ("VWMA vectorized", test_vwma),
        ("SMMA vectorized", test_smma),
        ("EMA vectorized", test_ema),
        ("SMA vectorized", test_sma),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        if test_indicator(name, test_func):
            passed += 1
        else:
            failed += 1

    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed out of {passed + failed} tests")

    if failed == 0:
        print("\n✓ All tests passed!")
        sys.exit(0)
    else:
        print(f"\n✗ {failed} test(s) failed")
        sys.exit(1)
