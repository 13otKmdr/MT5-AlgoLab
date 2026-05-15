#!/usr/bin/env python
"""
Verification script for pilot indicators
Tests that all pilot indicators can be imported and instantiated
"""
import sys
import numpy as np

# Add parent directory to path
sys.path.insert(0, '.')

def test_imports():
    """Test all pilot indicators can be imported"""
    print("Testing pilot indicator imports...")

    try:
        from DiscoveryEngine.indicators.pilot.momentum import Momentum
        print("✓ Momentum imported")
    except Exception as e:
        print(f"✗ Momentum import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.roc import ROC
        print("✓ ROC imported")
    except Exception as e:
        print(f"✗ ROC import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.dema import DEMA
        print("✓ DEMA imported")
    except Exception as e:
        print(f"✗ DEMA import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.rsi import RSI
        print("✓ RSI imported")
    except Exception as e:
        print(f"✗ RSI import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.atr import ATR
        print("✓ ATR imported")
    except Exception as e:
        print(f"✗ ATR import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.macd import MACD
        print("✓ MACD imported")
    except Exception as e:
        print(f"✗ MACD import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.cci import CCI
        print("✓ CCI imported")
    except Exception as e:
        print(f"✗ CCI import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.alma import ALMA
        print("✓ ALMA imported")
    except Exception as e:
        print(f"✗ ALMA import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.keltner_channel import KeltnerChannel
        print("✓ KeltnerChannel imported")
    except Exception as e:
        print(f"✗ KeltnerChannel import failed: {e}")
        return False

    try:
        from DiscoveryEngine.indicators.pilot.ichimoku import Ichimoku
        print("✓ Ichimoku imported")
    except Exception as e:
        print(f"✗ Ichimoku import failed: {e}")
        return False

    return True


def test_instantiation():
    """Test all pilot indicators can be instantiated"""
    print("\nTesting pilot indicator instantiation...")

    from DiscoveryEngine.indicators.pilot import (
        Momentum, ROC, DEMA, RSI, ATR, MACD, CCI, ALMA,
        KeltnerChannel, Ichimoku
    )

    indicators = [
        Momentum(), ROC(), DEMA(), RSI(), ATR(),
        MACD(), CCI(), ALMA(), KeltnerChannel(), Ichimoku()
    ]

    for indicator in indicators:
        try:
            assert hasattr(indicator, 'name'), f"{indicator.__class__.__name__} missing name property"
            assert hasattr(indicator, 'type'), f"{indicator.__class__.__name__} missing type property"
            assert hasattr(indicator, 'calculate'), f"{indicator.__class__.__name__} missing calculate method"
            print(f"✓ {indicator.__class__.__name__} instantiated")
        except Exception as e:
            print(f"✗ {indicator.__class__.__name__} instantiation failed: {e}")
            return False

    return True


def test_basic_calculation():
    """Test basic calculation with sample data"""
    print("\nTesting basic indicator calculations...")

    from DiscoveryEngine.indicators.pilot import (
        Momentum, ROC, DEMA, RSI, ATR, MACD, CCI, ALMA,
        KeltnerChannel, Ichimoku
    )

    # Create sample data
    np.random.seed(42)
    size = 50
    close = 100 + np.cumsum(np.random.randn(size) * 0.5)
    open_p = close + np.random.randn(size) * 0.2
    high = np.maximum(open_p, close) + np.abs(np.random.randn(size) * 0.3)
    low = np.minimum(open_p, close) - np.abs(np.random.randn(size) * 0.3)
    volume = 1000 + np.random.randint(0, 500, size)

    # Test each indicator
    try:
        # Momentum
        ind = Momentum()
        result = ind.calculate(open_p, high, low, close, volume, period=10)
        assert len(result) == len(close), "Momentum output shape mismatch"
        print("✓ Momentum calculation works")

        # ROC
        ind = ROC()
        result = ind.calculate(open_p, high, low, close, volume, period=10)
        assert len(result) == len(close), "ROC output shape mismatch"
        print("✓ ROC calculation works")

        # DEMA
        ind = DEMA()
        result = ind.calculate(open_p, high, low, close, volume, period=14)
        assert len(result) == len(close), "DEMA output shape mismatch"
        print("✓ DEMA calculation works")

        # RSI
        ind = RSI()
        result = ind.calculate(open_p, high, low, close, volume, period=14)
        assert len(result) == len(close), "RSI output shape mismatch"
        assert np.nanmin(result) >= 0 and np.nanmax(result) <= 100, "RSI values out of range"
        print("✓ RSI calculation works")

        # ATR
        ind = ATR()
        result = ind.calculate(open_p, high, low, close, volume, period=14)
        assert len(result) == len(close), "ATR output shape mismatch"
        print("✓ ATR calculation works")

        # MACD
        ind = MACD()
        result = ind.calculate(open_p, high, low, close, volume, fast=12, slow=26, signal=9)
        assert len(result) == len(close), "MACD output shape mismatch"
        print("✓ MACD calculation works")

        # CCI
        ind = CCI()
        result = ind.calculate(open_p, high, low, close, volume, period=20)
        assert len(result) == len(close), "CCI output shape mismatch"
        print("✓ CCI calculation works")

        # ALMA
        ind = ALMA()
        result = ind.calculate(open_p, high, low, close, volume, period=9, offset=0.85, sigma=6)
        assert len(result) == len(close), "ALMA output shape mismatch"
        print("✓ ALMA calculation works")

        # Keltner Channel
        ind = KeltnerChannel()
        result = ind.calculate(open_p, high, low, close, volume, period=20, multiplier=2)
        assert len(result) == len(close), "Keltner Channel output shape mismatch"
        print("✓ Keltner Channel calculation works")

        # Ichimoku
        ind = Ichimoku()
        result = ind.calculate(open_p, high, low, close, volume, tenkan_period=9)
        assert len(result) == len(close), "Ichimoku output shape mismatch"
        print("✓ Ichimoku calculation works")

    except Exception as e:
        print(f"✗ Calculation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == '__main__':
    print("=" * 60)
    print("PILOT INDICATOR VERIFICATION")
    print("=" * 60)

    success = True
    success &= test_imports()
    success &= test_instantiation()
    success &= test_basic_calculation()

    print("\n" + "=" * 60)
    if success:
        print("✓ ALL VERIFICATION TESTS PASSED")
        print("=" * 60)
        sys.exit(0)
    else:
        print("✗ SOME VERIFICATION TESTS FAILED")
        print("=" * 60)
        sys.exit(1)
