#!/usr/bin/env python
"""
Simple verification script to test that volume indicator tests are structured correctly.
This script runs a subset of tests to verify the implementation without requiring pytest.
"""

import sys
import os
import site

# Enable user site-packages
usersitepackages = site.getusersitepackages()
if usersitepackages not in sys.path:
    sys.path.append(usersitepackages)

# Add the project root to the path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.insert(0, project_root)

import numpy as np

# Import all indicators
from DiscoveryEngine.indicators.volume.obv import OBV
from DiscoveryEngine.indicators.volume.mfi import MFI
from DiscoveryEngine.indicators.volume.normalized_volume import NormalizedVolume
from DiscoveryEngine.indicators.volume.chaikin_money_flow import ChaikinMoneyFlow
from DiscoveryEngine.indicators.volume.volatility_ratio import VolatilityRatio
from DiscoveryEngine.indicators.volume.volume_oscillator import VolumeOscillator
from DiscoveryEngine.indicators.volume.bollinger_width import BollingerWidth
from DiscoveryEngine.indicators.volume.keltner_width import KeltnerWidth
from DiscoveryEngine.indicators.volume.donchian_width import DonchianWidth
from DiscoveryEngine.indicators.volume.chaikin_volatility import ChaikinVolatility
from DiscoveryEngine.indicators.volume.cmf import CMF
from DiscoveryEngine.indicators.volume.historical_volatility import HistoricalVolatility
from DiscoveryEngine.indicators.volume.klinger_oscillator import KlingerOscillator
from DiscoveryEngine.indicators.volume.mass_index import MassIndex
from DiscoveryEngine.indicators.volume.silence import Silence
from DiscoveryEngine.indicators.volume.stiffness import Stiffness
from DiscoveryEngine.indicators.volume.tdfi import TDFI
from DiscoveryEngine.indicators.volume.ttms import TTMS
from DiscoveryEngine.indicators.volume.ulcer_index import UlcerIndex
from DiscoveryEngine.indicators.volume.wae import WAE
from DiscoveryEngine.indicators.volume.william_vix_fix import WilliamVixFix


def test_indicator(indicator_class, name, test_data_func):
    """Test an indicator with basic data."""
    try:
        close, open_p, high, low, volume = test_data_func()
        indicator = indicator_class()
        result = indicator.calculate(open_p, high, low, close, volume)

        # Basic checks
        assert len(result) == len(close), f"{name}: Result length mismatch"
        print(f"✓ {name}: Basic test passed")
        return True
    except Exception as e:
        print(f"✗ {name}: Failed - {e}")
        return False


def basic_test_data():
    """Generate basic test data."""
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 11)
    return close, open_p, high, low, volume


def long_test_data():
    """Generate longer test data for indicators with longer periods."""
    close = np.array([10.0 + i*0.5 for i in range(120)])
    open_p = close.copy()
    high = close + 0.5
    low = close - 0.5
    volume = np.array([1000] * 120)
    return close, open_p, high, low, volume


def main():
    """Run all basic tests."""
    print("Running volume indicator verification tests...\n")

    results = []

    # Test all indicators
    indicators = [
        (OBV, "OBV", basic_test_data),
        (MFI, "MFI", basic_test_data),
        (NormalizedVolume, "NormalizedVolume", basic_test_data),
        (ChaikinMoneyFlow, "ChaikinMoneyFlow", basic_test_data),
        (VolatilityRatio, "VolatilityRatio", basic_test_data),
        (VolumeOscillator, "VolumeOscillator", basic_test_data),
        (BollingerWidth, "BollingerWidth", basic_test_data),
        (KeltnerWidth, "KeltnerWidth", basic_test_data),
        (DonchianWidth, "DonchianWidth", basic_test_data),
        (ChaikinVolatility, "ChaikinVolatility", basic_test_data),
        (CMF, "CMF", basic_test_data),
        (HistoricalVolatility, "HistoricalVolatility", basic_test_data),
        (KlingerOscillator, "KlingerOscillator", basic_test_data),
        (MassIndex, "MassIndex", basic_test_data),
        (Silence, "Silence", long_test_data),
        (Stiffness, "Stiffness", long_test_data),
        (TDFI, "TDFI", basic_test_data),
        (TTMS, "TTMS", long_test_data),
        (UlcerIndex, "UlcerIndex", basic_test_data),
        (WAE, "WAE", basic_test_data),
        (WilliamVixFix, "WilliamVixFix", basic_test_data),
    ]

    for indicator_class, name, data_func in indicators:
        results.append(test_indicator(indicator_class, name, data_func))

    print(f"\n{'='*60}")
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} indicators passed basic tests")

    if passed == total:
        print("✓ All indicators can be instantiated and calculate()")
        return 0
    else:
        print("✗ Some indicators failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
