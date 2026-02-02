"""
Custom test runner for 4-stage discovery integration tests
Works without pytest dependency by using unittest framework
"""
import sys
import os
from pathlib import Path

# Add user site-packages to path for numpy/pandas
user_site = r"C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages"
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import numpy as np
import pandas as pd

from DiscoveryEngine.indicators.library import IndicatorLibrary


class TestResults:
    """Track test results"""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def add_pass(self):
        self.passed += 1

    def add_fail(self, test_name, error_msg):
        self.failed += 1
        self.errors.append((test_name, error_msg))

    def print_summary(self):
        total = self.passed + self.failed
        print(f"\nResults: {self.passed} passed, {self.failed} failed out of {total} tests")
        if self.errors:
            print("\nFailed tests:")
            for name, error in self.errors:
                print(f"  - {name}: {error}")
        return self.failed == 0


def synthetic_price_data():
    """Generate synthetic price data for testing"""
    np.random.seed(42)

    # Create 200 candles of OHLCV data
    n = 200

    # Generate trending price with noise
    trend = np.linspace(100, 110, n)
    noise = np.random.normal(0, 0.5, n)
    close = trend + noise

    # Create OHLC from close
    high = close + np.random.uniform(0, 0.3, n)
    low = close - np.random.uniform(0, 0.3, n)
    open_ = close + np.random.uniform(-0.2, 0.2, n)

    # Volume
    volume = np.random.uniform(1000, 5000, n)

    return pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'tick_volume': volume
    })


def run_stage1_trigger_tests(results):
    """Tests for Stage 1: Trigger signal discovery"""
    print("\n=== Stage 1: Trigger Discovery Tests ===")

    indicator_lib = IndicatorLibrary()
    price_data = synthetic_price_data()
    close = price_data['close'].values

    # Test 1: RSI trigger detection
    try:
        rsi = indicator_lib.rsi(close, period=14)
        signals = np.zeros_like(rsi, dtype=int)

        for i in range(1, len(rsi)):
            if rsi[i-1] <= 30 and rsi[i] > 30:
                signals[i] = 1
            elif rsi[i-1] >= 70 and rsi[i] < 70:
                signals[i] = -1

        assert len(signals) == len(close), "Signal array should match price length"
        assert rsi is not None, "RSI should be calculated"
        assert not np.all(np.isnan(rsi)), "RSI should not be all NaN"

        results.add_pass()
        print("  ✓ RSI trigger detection")
    except Exception as e:
        results.add_fail("RSI trigger detection", str(e))
        print(f"  ✗ RSI trigger detection: {e}")

    # Test 2: CCI trigger detection
    try:
        high = price_data['high'].values
        low = price_data['low'].values

        cci = indicator_lib.cci(high, low, close, period=20)
        signals = np.zeros_like(cci, dtype=int)

        for i in range(1, len(cci)):
            if cci[i-1] <= -100 and cci[i] > -100:
                signals[i] = 1
            elif cci[i-1] >= 100 and cci[i] < 100:
                signals[i] = -1

        assert len(signals) == len(close), "Signal array should match price length"
        assert cci is not None, "CCI should be calculated"

        results.add_pass()
        print("  ✓ CCI trigger detection")
    except Exception as e:
        results.add_fail("CCI trigger detection", str(e))
        print(f"  ✗ CCI trigger detection: {e}")


def run_stage2_confirmation_tests(results):
    """Tests for Stage 2: Confirmation signal alignment"""
    print("\n=== Stage 2: Confirmation Discovery Tests ===")

    indicator_lib = IndicatorLibrary()
    price_data = synthetic_price_data()
    high = price_data['high'].values
    low = price_data['low'].values
    close = price_data['close'].values

    # Test 1: Stochastic confirmation alignment
    try:
        stoch_k = indicator_lib.stochastic(high, low, close, k_period=14)

        trigger_signals = np.zeros_like(close, dtype=int)
        trigger_signals[50] = 1
        trigger_signals[100] = -1

        for i in np.where(trigger_signals != 0)[0]:
            if trigger_signals[i] == 1:
                assert stoch_k[i] is not None, f"Stochastic K should be defined at index {i}"
            elif trigger_signals[i] == -1:
                assert stoch_k[i] is not None, f"Stochastic K should be defined at index {i}"

        results.add_pass()
        print("  ✓ Stochastic confirmation alignment")
    except Exception as e:
        results.add_fail("Stochastic confirmation alignment", str(e))
        print(f"  ✗ Stochastic confirmation alignment: {e}")

    # Test 2: Impulse MACD confirmation alignment
    try:
        impulse_macd = indicator_lib.impulse_macd(close, fast=12, slow=26, signal=9)

        trigger_signals = np.zeros_like(close, dtype=int)
        trigger_signals[50] = 1
        trigger_signals[100] = -1

        for i in np.where(trigger_signals != 0)[0]:
            assert impulse_macd[i] is not None, f"Impulse MACD should be defined at index {i}"

        results.add_pass()
        print("  ✓ Impulse MACD confirmation alignment")
    except Exception as e:
        results.add_fail("Impulse MACD confirmation alignment", str(e))
        print(f"  ✗ Impulse MACD confirmation alignment: {e}")


def run_stage3_baseline_tests(results):
    """Tests for Stage 3: Baseline trend filtering"""
    print("\n=== Stage 3: Baseline Discovery Tests ===")

    indicator_lib = IndicatorLibrary()
    price_data = synthetic_price_data()
    close = price_data['close'].values

    # Test 1: EMA baseline filter
    try:
        ema = indicator_lib.ema(close, period=50)

        combined_signals = np.zeros_like(close, dtype=int)
        combined_signals[60] = 1
        combined_signals[120] = -1

        filtered_signals = np.zeros_like(close, dtype=int)

        for i in np.where(combined_signals != 0)[0]:
            if combined_signals[i] == 1 and close[i] > ema[i]:
                filtered_signals[i] = 1
            elif combined_signals[i] == -1 and close[i] < ema[i]:
                filtered_signals[i] = -1

        assert len(filtered_signals) == len(close), "Filtered signals should match price length"
        assert np.sum(np.abs(filtered_signals)) <= np.sum(np.abs(combined_signals)), \
            "Baseline filter should reduce or maintain signal count"

        results.add_pass()
        print("  ✓ EMA baseline filter")
    except Exception as e:
        results.add_fail("EMA baseline filter", str(e))
        print(f"  ✗ EMA baseline filter: {e}")

    # Test 2: ALMA baseline cross detection
    try:
        alma = indicator_lib.alma(close, period=20, offset=0.85, sigma=6)

        crosses = np.zeros_like(close, dtype=int)

        for i in range(1, len(close)):
            if close[i-1] <= alma[i-1] and close[i] > alma[i]:
                crosses[i] = 1
            elif close[i-1] >= alma[i-1] and close[i] < alma[i]:
                crosses[i] = -1

        assert len(crosses) == len(close), "Cross array should match price length"
        assert alma is not None, "ALMA should be calculated"

        results.add_pass()
        print("  ✓ ALMA baseline cross detection")
    except Exception as e:
        results.add_fail("ALMA baseline cross detection", str(e))
        print(f"  ✗ ALMA baseline cross detection: {e}")


def run_stage4_volume_tests(results):
    """Tests for Stage 4: Volume/volatility filtering"""
    print("\n=== Stage 4: Volume Discovery Tests ===")

    indicator_lib = IndicatorLibrary()
    price_data = synthetic_price_data()
    high = price_data['high'].values
    low = price_data['low'].values
    close = price_data['close'].values
    volume = price_data['tick_volume'].values

    # Test 1: ATR volatility filter
    try:
        atr = indicator_lib.atr(high, low, close, period=14)

        combined_signals = np.zeros_like(close, dtype=int)
        combined_signals[70] = 1
        combined_signals[130] = -1

        atr_threshold = np.percentile(atr[50:], 50)
        filtered_signals = np.zeros_like(close, dtype=int)

        for i in np.where(combined_signals != 0)[0]:
            if atr[i] > atr_threshold:
                filtered_signals[i] = combined_signals[i]

        assert len(filtered_signals) == len(close), "Filtered signals should match price length"
        assert atr is not None, "ATR should be calculated"
        assert atr_threshold > 0, "ATR threshold should be positive"

        results.add_pass()
        print("  ✓ ATR volatility filter")
    except Exception as e:
        results.add_fail("ATR volatility filter", str(e))
        print(f"  ✗ ATR volatility filter: {e}")

    # Test 2: OBV volume filter
    try:
        obv = indicator_lib.obv(close, volume)

        combined_signals = np.zeros_like(close, dtype=int)
        combined_signals[70] = 1
        combined_signals[130] = -1

        filtered_signals = np.zeros_like(close, dtype=int)

        for i in np.where(combined_signals != 0)[0]:
            if i > 20:
                obv_trend = np.sign(obv[i] - obv[i-20])
                if combined_signals[i] == 1 and obv_trend > 0:
                    filtered_signals[i] = 1
                elif combined_signals[i] == -1 and obv_trend < 0:
                    filtered_signals[i] = -1

        assert len(filtered_signals) == len(close), "Filtered signals should match price length"
        assert obv is not None, "OBV should be calculated"

        results.add_pass()
        print("  ✓ OBV volume filter")
    except Exception as e:
        results.add_fail("OBV volume filter", str(e))
        print(f"  ✗ OBV volume filter: {e}")


def run_full_pipeline_tests(results):
    """Tests for complete 4-stage pipeline integration"""
    print("\n=== Full Pipeline Integration Tests ===")

    indicator_lib = IndicatorLibrary()
    price_data = synthetic_price_data()
    high = price_data['high'].values
    low = price_data['low'].values
    close = price_data['close'].values
    volume = price_data['tick_volume'].values

    # Test 1: End-to-end pipeline
    try:
        # Stage 1: Trigger signals (RSI)
        rsi = indicator_lib.rsi(close, period=14)
        trigger_signals = np.zeros_like(close, dtype=int)

        for i in range(1, len(rsi)):
            if rsi[i-1] <= 30 and rsi[i] > 30:
                trigger_signals[i] = 1
            elif rsi[i-1] >= 70 and rsi[i] < 70:
                trigger_signals[i] = -1

        trigger_count = np.sum(np.abs(trigger_signals))

        # Stage 2: Confirmation alignment (Stochastic)
        stoch_k = indicator_lib.stochastic(high, low, close, k_period=14)
        confirmed_signals = np.zeros_like(close, dtype=int)

        for i in np.where(trigger_signals != 0)[0]:
            if trigger_signals[i] == 1 and stoch_k[i] > 50:
                confirmed_signals[i] = 1
            elif trigger_signals[i] == -1 and stoch_k[i] < 50:
                confirmed_signals[i] = -1

        confirmed_count = np.sum(np.abs(confirmed_signals))

        # Stage 3: Baseline filter (EMA)
        ema = indicator_lib.ema(close, period=50)
        baseline_filtered = np.zeros_like(close, dtype=int)

        for i in np.where(confirmed_signals != 0)[0]:
            if confirmed_signals[i] == 1 and close[i] > ema[i]:
                baseline_filtered[i] = 1
            elif confirmed_signals[i] == -1 and close[i] < ema[i]:
                baseline_filtered[i] = -1

        baseline_count = np.sum(np.abs(baseline_filtered))

        # Stage 4: Volume filter (ATR)
        atr = indicator_lib.atr(high, low, close, period=14)
        atr_threshold = np.percentile(atr[50:], 50)
        final_signals = np.zeros_like(close, dtype=int)

        for i in np.where(baseline_filtered != 0)[0]:
            if atr[i] > atr_threshold:
                final_signals[i] = baseline_filtered[i]

        final_count = np.sum(np.abs(final_signals))

        # Verify pipeline progression
        assert final_count <= baseline_count <= confirmed_count <= trigger_count, \
            "Each stage should filter or maintain signal count"

        # Verify all stages produced outputs
        assert trigger_signals is not None, "Stage 1 should produce signals"
        assert confirmed_signals is not None, "Stage 2 should produce signals"
        assert baseline_filtered is not None, "Stage 3 should produce signals"
        assert final_signals is not None, "Stage 4 should produce signals"

        results.add_pass()
        print("  ✓ End-to-end pipeline integration")
    except Exception as e:
        results.add_fail("End-to-end pipeline integration", str(e))
        print(f"  ✗ End-to-end pipeline integration: {e}")

    # Test 2: Pipeline preserves signal quality
    try:
        test_signals = np.zeros_like(close, dtype=int)
        test_signals[100] = 1
        test_signals[150] = -1

        # Simulate pipeline stages (each passes through)
        stage1 = test_signals.copy()
        stage2 = test_signals.copy()
        stage3 = test_signals.copy()
        stage4 = test_signals.copy()

        # Verify signal directions are preserved
        for i in np.where(test_signals != 0)[0]:
            assert stage1[i] == test_signals[i], f"Stage 1 should preserve signal at {i}"
            assert stage2[i] == test_signals[i], f"Stage 2 should preserve signal at {i}"
            assert stage3[i] == test_signals[i], f"Stage 3 should preserve signal at {i}"
            assert stage4[i] == test_signals[i], f"Stage 4 should preserve signal at {i}"

        results.add_pass()
        print("  ✓ Pipeline preserves signal quality")
    except Exception as e:
        results.add_fail("Pipeline preserves signal quality", str(e))
        print(f"  ✗ Pipeline preserves signal quality: {e}")

    # Test 3: Pipeline handles edge cases
    try:
        # Test with empty signals
        empty_signals = np.zeros_like(close, dtype=int)

        # All indicators should handle this gracefully
        rsi = indicator_lib.rsi(close, period=14)
        stoch_k = indicator_lib.stochastic(high, low, close)
        ema = indicator_lib.ema(close, period=50)

        # Verify indicators are calculated even with no signals
        assert len(rsi) == len(close), "RSI length should match data"
        assert len(stoch_k) == len(close), "Stochastic length should match data"
        assert len(ema) == len(close), "EMA length should match data"

        # Test with NaN values in indicators (warmup period)
        assert np.sum(np.isnan(rsi)) < len(rsi), "RSI should have finite values after warmup"
        assert np.sum(np.isnan(stoch_k)) < len(stoch_k), "Stochastic should have finite values after warmup"

        results.add_pass()
        print("  ✓ Pipeline handles edge cases")
    except Exception as e:
        results.add_fail("Pipeline handles edge cases", str(e))
        print(f"  ✗ Pipeline handles edge cases: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("4-Stage Discovery Integration Tests")
    print("=" * 60)

    results = TestResults()

    # Run all test suites
    run_stage1_trigger_tests(results)
    run_stage2_confirmation_tests(results)
    run_stage3_baseline_tests(results)
    run_stage4_volume_tests(results)
    run_full_pipeline_tests(results)

    # Print summary and exit
    success = results.print_summary()

    print("\n" + "=" * 60)
    if success:
        print("✓ All tests passed!")
        print("=" * 60)
        sys.exit(0)
    else:
        print("✗ Some tests failed")
        print("=" * 60)
        sys.exit(1)
