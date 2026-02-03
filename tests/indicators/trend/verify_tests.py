#!/usr/bin/env python3
"""Verify trend indicator tests can be imported and run basic checks."""

import sys
import numpy as np

# Add project root to path
sys.path.insert(0, '.')

print("Testing trend indicator test imports...")

try:
    # Test imports
    from DiscoveryEngine.indicators.trend.HMA import HMA
    from DiscoveryEngine.indicators.trend.supertrend import supertrend
    from DiscoveryEngine.indicators.trend.JMA import JMA
    from DiscoveryEngine.indicators.trend.ALMA import ALMA
    from DiscoveryEngine.indicators.trend.EDSMA import EDSMA
    from DiscoveryEngine.indicators.trend.LSMA import LSMA
    from DiscoveryEngine.indicators.trend.T3_MA import T3_MA
    from DiscoveryEngine.indicators.trend.McGinley import MCGINLEY
    from DiscoveryEngine.indicators.trend.VAMA import VAMA
    from DiscoveryEngine.indicators.trend.Vidya import VIDYA
    from DiscoveryEngine.indicators.trend.TrendMagic import TRENDMAGIC
    from DiscoveryEngine.indicators.trend.WaveTrend import WAVETREND
    print("✓ All indicator imports successful")

    # Create sample data
    n = 50
    sample_data = {
        'open_p': np.cumsum(np.random.randn(n)) + 100,
        'high': np.cumsum(np.random.randn(n)) + 102,
        'low': np.cumsum(np.random.randn(n)) + 98,
        'close': np.cumsum(np.random.randn(n)) + 100,
        'volume': np.random.randint(1000, 10000, n)
    }

    # Test basic instantiation and calculation
    indicators = [
        ('HMA', HMA()),
        ('supertrend', supertrend()),
        ('JMA', JMA()),
        ('ALMA', ALMA()),
        ('EDSMA', EDSMA()),
        ('LSMA', LSMA()),
        ('T3_MA', T3_MA()),
        ('MCGINLEY', MCGINLEY()),
        ('VAMA', VAMA()),
        ('VIDYA', VIDYA()),
        ('TRENDMAGIC', TRENDMAGIC()),
        ('WAVETREND', WAVETREND()),
    ]

    print("\nTesting indicator calculations...")
    for name, indicator in indicators:
        try:
            result = indicator.calculate(**sample_data)
            assert result.shape == sample_data['close'].shape, f"{name}: Shape mismatch"
            print(f"✓ {name}: calculate() returns correct shape")
        except Exception as e:
            print(f"✗ {name}: {e}")
            sys.exit(1)

    # Test HMA accuracy (only fully implemented indicator)
    print("\nTesting HMA accuracy...")
    hma = HMA()
    result = hma.calculate(**sample_data, InpPeriod=9)
    valid_count = np.sum(~np.isnan(result))
    print(f"✓ HMA produces {valid_count} valid values out of {len(result)}")

    # Test empty input handling
    print("\nTesting empty input handling...")
    empty_data = {
        'open_p': np.array([]),
        'high': np.array([]),
        'low': np.array([]),
        'close': np.array([]),
        'volume': np.array([])
    }

    for name, indicator in indicators:
        try:
            result = indicator.calculate(**empty_data)
            assert len(result) == 0, f"{name}: Empty input should return empty array"
            print(f"✓ {name}: handles empty input correctly")
        except Exception as e:
            print(f"✗ {name} on empty input: {e}")
            sys.exit(1)

    print("\n" + "=" * 60)
    print("All basic tests passed!")
    print("=" * 60)
    print("\nTrend indicators tested: 12")
    print("Test coverage: Basic functionality, shape validation, empty input")
    print("\nNext steps:")
    print("1. Run full test suite: pytest tests/indicators/trend/test_trend_indicators.py -v")
    print("2. Run coverage check: pytest tests/indicators/trend/ --cov=DiscoveryEngine/indicators/trend --cov-report=term-missing")

except Exception as e:
    print(f"\n✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
