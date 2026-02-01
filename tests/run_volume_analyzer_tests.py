"""
Custom test runner for tests/test_volume_analyzer.py
Works without pytest dependency for environments where pytest is not installed.
"""
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np

# Import the analyzer
from DiscoveryEngine.main_volume_analyzer import VolumeAnalyzer


class TestRunner:
    """Simple test runner to execute tests without pytest"""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.analyzer = VolumeAnalyzer()

    def run_test(self, test_func, test_name):
        """Run a single test function"""
        try:
            test_func(self.analyzer)
            self.passed += 1
            print(f"✓ {test_name}")
            return True
        except AssertionError as e:
            self.failed += 1
            self.errors.append((test_name, str(e)))
            print(f"✗ {test_name}")
            print(f"  Error: {e}")
            return False
        except Exception as e:
            self.failed += 1
            self.errors.append((test_name, f"Unexpected error: {e}"))
            print(f"✗ {test_name}")
            print(f"  Error: {e}")
            return False

    def print_summary(self):
        """Print test summary"""
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"Results: {self.passed} passed, {self.failed} failed out of {total} tests")
        print(f"{'='*60}")

        if self.errors:
            print("\nFailed tests:")
            for name, error in self.errors:
                print(f"  - {name}")


# Test Functions from TestCrossoverDetection
def test_bullish_crossover(analyzer):
    """Indicator crosses above zero -> long signal"""
    data = np.array([0.0, -0.5, -0.2, 0.1, 0.5, 0.3])
    result = analyzer._detect_crossover(data)
    assert result[0] == 0, "No signal at start (no previous value)"
    assert result[3] == 1, "Should detect bullish cross at index 3"
    assert np.sum(result) == 1, "Only one bullish signal expected"


def test_bearish_crossover(analyzer):
    """Indicator crosses below zero -> short signal"""
    data = np.array([0.0, 0.5, 0.2, -0.1, -0.5, -0.3])
    result = analyzer._detect_crossover(data)
    assert result[0] == 0, "No signal at start"
    assert result[3] == -1, "Should detect bearish cross at index 3"
    assert np.sum(result) == -1, "Only one bearish signal expected"


def test_no_crossover(analyzer):
    """Indicator stays positive -> no signals"""
    data = np.array([1.0, 1.5, 2.0, 2.5, 3.0, 3.5])
    result = analyzer._detect_crossover(data)
    assert np.sum(np.abs(result)) == 0, "No crosses should be detected (stays above zero)"


def test_multiple_crossovers(analyzer):
    """Indicator oscillates around zero -> multiple signals"""
    data = np.array([0.0, 1.0, -1.0, 1.0, -1.0, 0.5])
    result = analyzer._detect_crossover(data)
    assert result[1] == 1, "Bullish cross at index 1"
    assert result[2] == -1, "Bearish cross at index 2"
    assert result[3] == 1, "Bullish cross at index 3"
    assert result[4] == -1, "Bearish cross at index 4"
    assert np.count_nonzero(result) == 4, "Four signals expected"


def test_touch_at_zero(analyzer):
    """Indicator touches zero without crossing -> no signal"""
    data = np.array([0.0, 1.0, 0.0, 1.0, 0.0, 1.0])
    result = analyzer._detect_crossover(data)
    assert result[2] == 0, "Touch from above should not signal"
    assert result[3] == 1, "Cross from zero to positive should signal"


def test_cross_from_zero(analyzer):
    """Starting at zero then positive -> bullish signal"""
    data = np.array([0.0, 0.0, 0.5, 1.0, 1.5, 2.0])
    result = analyzer._detect_crossover(data)
    assert result[2] == 1, "Cross from 0 to 0.5 should trigger at index 2"


def test_negative_to_positive_cross(analyzer):
    """Cross from negative to positive -> bullish signal"""
    data = np.array([-1.5, -1.0, -0.5, 0.5, 1.0, 1.5])
    result = analyzer._detect_crossover(data)
    assert result[3] == 1, "Should detect cross at index 3"


def test_cross_from_positive_to_negative(analyzer):
    """Cross from positive to negative -> bearish signal"""
    data = np.array([1.5, 1.0, 0.5, -0.5, -1.0, -1.5])
    result = analyzer._detect_crossover(data)
    assert result[3] == -1, "Should detect bearish cross at index 3"


# Test Functions from TestStateExtraction
def test_state_above_threshold(analyzer):
    """Data above threshold -> bullish state"""
    data = np.array([0.0, 0.3, 0.5, 0.7, 0.4, 0.2])
    config = {'threshold': 0.25}
    result = analyzer._get_state(data, config)
    assert result[0] == 1, "Zero value should be bullish (above threshold)"
    assert result[1] == 1, "0.3 should be bullish"
    assert result[2] == 1, "0.5 should be bullish"
    assert result[3] == 1, "0.7 should be bullish"


def test_state_below_threshold(analyzer):
    """Data below threshold -> bearish state"""
    data = np.array([0.0, -0.3, -0.5, -0.7, -0.4, -0.2])
    config = {'threshold': 0.0}
    result = analyzer._get_state(data, config)
    assert result[0] == 0, "Zero value should be neutral (at threshold)"
    assert result[1] == -1, "-0.3 should be bearish"
    assert result[2] == -1, "-0.5 should be bearish"


def test_state_at_threshold(analyzer):
    """Data at threshold boundary -> neutral state"""
    data = np.array([0.0, 0.5, 0.5, 0.5, 0.3, 0.7])
    config = {'threshold': 0.5}
    result = analyzer._get_state(data, config)
    assert result[1] == 0, "Value at threshold should be neutral"
    assert result[2] == 0, "Value at threshold should be neutral"
    assert result[4] == -1, "0.3 < 0.5 should be bearish"
    assert result[5] == 1, "0.7 > 0.5 should be bullish"


def test_state_cross_zero_type(analyzer):
    """cross_zero signal type uses -threshold for bearish"""
    data = np.array([0.0, 0.5, 0.0, -0.5, 0.0, 0.5])
    config = {'signal_type': 'cross_zero', 'threshold': 0.0}
    result = analyzer._get_state(data, config)
    assert result[0] == 0, "Zero at threshold is neutral"
    assert result[1] == 1, "Positive is bullish"
    assert result[2] == 0, "Zero is neutral"
    assert result[3] == -1, "Negative should be bearish"


def test_state_non_cross_zero_type(analyzer):
    """Non-cross-zero type uses threshold for bearish"""
    data = np.array([0.0, 0.5, 0.3, 0.1, -0.1, -0.3])
    config = {'signal_type': 'other', 'threshold': 0.2}
    result = analyzer._get_state(data, config)
    assert result[0] == -1, "0.0 < 0.2 should be bearish"
    assert result[1] == 1, "0.5 > 0.2 should be bullish"
    assert result[2] == 1, "0.3 > 0.2 should be bullish"
    assert result[3] == -1, "0.1 < 0.2 should be bearish"


def test_state_all_neutral(analyzer):
    """All data exactly at threshold -> all neutral"""
    data = np.array([0.5, 0.5, 0.5, 0.5, 0.5])
    config = {'threshold': 0.5}
    result = analyzer._get_state(data, config)
    assert np.all(result == 0), "All values at threshold should be neutral"


def test_state_high_threshold(analyzer):
    """High threshold with low values -> mostly bearish"""
    data = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
    config = {'threshold': 1.0}
    result = analyzer._get_state(data, config)
    assert np.all(result == -1), "All values below high threshold should be bearish"


def test_state_empty_config(analyzer):
    """Empty config dict -> uses default threshold 0.0"""
    data = np.array([0.5, -0.5, 0.3, -0.3])
    config = {}
    result = analyzer._get_state(data, config)
    assert result[0] == 1, "0.5 > 0 should be bullish"
    assert result[1] == -1, "-0.5 < 0 should be bearish"


# Test Functions from TestParameterGeneration
def test_empty_param_ranges(analyzer):
    """Empty param ranges -> return single empty dict"""
    ranges = {}
    result = analyzer._generate_params(ranges)
    assert result == [{}], "Should return single empty dict"


def test_single_parameter(analyzer):
    """Single parameter with range -> generate all values"""
    ranges = {'period': [10, 20, 5]}
    result = analyzer._generate_params(ranges)
    assert len(result) == 3, "Should generate 3 param sets (10, 15, 20)"
    assert result[0] == {'period': 10}, "First param set incorrect"
    assert result[1] == {'period': 15}, "Second param set incorrect"
    assert result[2] == {'period': 20}, "Third param set incorrect"


def test_single_parameter_step_1(analyzer):
    """Single parameter with step=1 -> generate all values"""
    ranges = {'period': [5, 8, 1]}
    result = analyzer._generate_params(ranges)
    assert len(result) == 4, "Should generate 4 param sets (5, 6, 7, 8)"
    assert result[0] == {'period': 5}
    assert result[-1] == {'period': 8}


def test_large_range_with_step(analyzer):
    """Large parameter range with step 10"""
    ranges = {'ma_period': [20, 50, 10]}
    result = analyzer._generate_params(ranges)
    assert len(result) == 4, "Should generate 4 param sets (20, 30, 40, 50)"
    expected_values = [20, 30, 40, 50]
    actual_values = [p['ma_period'] for p in result]
    assert actual_values == expected_values, "Generated values incorrect"


def test_single_value_range(analyzer):
    """Parameter with min equals max -> single value"""
    ranges = {'period': [14, 14, 1]}
    result = analyzer._generate_params(ranges)
    assert len(result) == 1, "Should generate single param set"
    assert result[0] == {'period': 14}, "Param set incorrect"


def test_invalid_not_list(analyzer):
    """Invalid range format (not a list) -> return empty dict"""
    ranges = {'period': 'invalid'}
    result = analyzer._generate_params(ranges)
    assert result == [{}], "Should handle invalid format gracefully"


def test_invalid_wrong_length(analyzer):
    """Range with wrong number of elements -> return empty dict"""
    ranges = {'period': [10, 20]}
    result = analyzer._generate_params(ranges)
    assert result == [{}], "Should handle invalid range length gracefully"


# Test Functions from TestSignalScoring
def test_perfect_long_signal(analyzer):
    """Long signal with continuous upward movement -> high positive score"""
    signals = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    close = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0, 112.0, 113.0, 114.0])
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    assert result['signal_count'] == 1, "Should score 1 signal"
    assert result['win_rate'] == 1.0, "Should have 100% win rate (perfect upward movement)"
    assert result['average_score'] > 0, "Should have positive score"
    assert 'signal_weighted_score' in result, "Should include signal_weighted_score"


def test_perfect_short_signal(analyzer):
    """Short signal with continuous downward movement -> high positive score"""
    signals = np.array([0, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    close = np.array([100.0, 99.0, 98.0, 97.0, 96.0, 95.0, 94.0, 93.0, 92.0, 91.0, 90.0, 89.0, 88.0, 87.0, 86.0])
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    assert result['signal_count'] == 1, "Should score 1 signal"
    assert result['win_rate'] == 1.0, "Should have 100% win rate (perfect downward movement)"
    assert result['average_score'] > 0, "Should have positive score"


def test_losing_long_signal(analyzer):
    """Long signal but price drops -> negative score"""
    signals = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    close = np.array([100.0, 99.0, 98.0, 97.0, 96.0, 95.0, 94.0, 93.0, 92.0, 91.0, 90.0, 89.0, 88.0, 87.0, 86.0])
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    assert result['signal_count'] == 1, "Should score 1 signal"
    assert result['win_rate'] == 0.0, "Should have 0% win rate (price went against signal)"
    assert result['average_score'] < 0, "Should have negative score"


def test_multiple_signals_mixed_results(analyzer):
    """Multiple signals with mixed outcomes -> weighted metrics"""
    signals = np.array([0, 1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0])
    close = np.array([
        100.0, 101.0, 102.0, 103.0, 104.0, 105.0,
        106.0, 105.0, 104.0, 103.0, 102.0,
        101.0, 100.0, 99.0, 98.0
    ])
    high = close + 0.5
    low = close - 0.5
    forward_bars = 3
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    assert result['signal_count'] == 3, "Should score 3 signals"
    assert 0.3 < result['win_rate'] < 0.7, "Should have mixed win rate (2/3 ≈ 66%)"


def test_no_signals(analyzer):
    """No signals -> return zero metrics"""
    signals = np.zeros(20, dtype=int)
    close = np.linspace(100, 120, 20)
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    assert result['signal_count'] == 0, "No signals to score"
    assert result['average_score'] == 0, "Average score should be 0"


def test_signal_at_end_insufficient_data(analyzer):
    """Signal near end with insufficient forward bars -> not scored"""
    signals = np.zeros(20, dtype=int)
    signals[18] = 1
    close = np.linspace(100, 120, 20)
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    assert result['signal_count'] == 0, "Signal should not be scored (insufficient forward data)"


def test_score_metrics_completeness(analyzer):
    """Verify all expected metrics are present in score dict"""
    signals = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    close = np.linspace(100, 114, 15)
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    expected_keys = [
        'signal_count', 'average_score', 'win_rate',
        'signal_weighted_score', 'opportunity_score', 'total_score'
    ]
    for key in expected_keys:
        assert key in result, f"Missing expected key: {key}"


def test_signal_weighted_score_increases_with_signals(analyzer):
    """More signals with same quality -> higher signal-weighted score"""
    signals_single = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    signals_multi = np.array([0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0])
    close = np.linspace(100, 114, 15)
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result_single = analyzer._score_signals(signals_single, close, high, low, forward_bars)
    result_multi = analyzer._score_signals(signals_multi, close, high, low, forward_bars)
    assert result_multi['signal_weighted_score'] > result_single['signal_weighted_score'], \
        "Signal-weighted score should increase with more signals"


def test_opportunity_score(analyzer):
    """Opportunity score combines win rate and signal count"""
    signals_high_wr = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    signals_more = np.array([0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0])
    close = np.linspace(100, 114, 15)
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result_high_wr = analyzer._score_signals(signals_high_wr, close, high, low, forward_bars)
    result_more = analyzer._score_signals(signals_more, close, high, low, forward_bars)
    expected_high_wr = result_high_wr['win_rate'] * result_high_wr['signal_count']
    expected_more = result_more['win_rate'] * result_more['signal_count']
    assert result_high_wr['opportunity_score'] == expected_high_wr, \
        "Opportunity score calculation incorrect"
    assert result_more['opportunity_score'] == expected_more, \
        "Opportunity score calculation incorrect"


def test_total_score(analyzer):
    """Total score is average_score multiplied by signal count"""
    signals = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    close = np.linspace(100, 114, 15)
    high = close + 0.5
    low = close - 0.5
    forward_bars = 14
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    expected_total = result['average_score'] * result['signal_count']
    assert result['total_score'] == expected_total, \
        "Total score should be average_score * signal_count"


# Test Functions from TestEdgeCases
def test_empty_crossover_data(analyzer):
    """Empty indicator data -> no crossover signals"""
    data = np.array([])
    result = analyzer._detect_crossover(data)
    assert len(result) == 0, "Empty data should produce empty signals"


def test_single_crossover_value(analyzer):
    """Single data point -> no crossover (need at least 2)"""
    data = np.array([1.5])
    result = analyzer._detect_crossover(data)
    assert result[0] == 0, "Single value cannot produce crossover signal"


def test_empty_state_data(analyzer):
    """Empty data for state extraction -> empty state array"""
    data = np.array([])
    config = {'threshold': 0.0}
    result = analyzer._get_state(data, config)
    assert len(result) == 0, "Empty data should produce empty state"


def test_zero_forward_bars(analyzer):
    """Zero forward bars in scoring -> no signals scored"""
    signals = np.array([0, 1, 0, 0, 0])
    close = np.array([100.0, 101.0, 102.0, 103.0, 104.0])
    high = close + 0.5
    low = close - 0.5
    forward_bars = 0
    result = analyzer._score_signals(signals, close, high, low, forward_bars)
    assert result['signal_count'] == 0, "No signals should be scored with 0 forward bars"


def test_nan_handling_in_crossover(analyzer):
    """Data with NaN values -> should not crash"""
    data = np.array([0.0, 0.5, np.nan, -0.5, 0.0])
    result = analyzer._detect_crossover(data)
    assert len(result) == len(data), "Result should match input length"


def test_negative_threshold_in_state(analyzer):
    """Negative threshold value"""
    data = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
    config = {'threshold': -0.3}
    result = analyzer._get_state(data, config)
    assert result[0] == -1, "-1.0 < -0.3 should be bearish"
    assert result[2] == 1, "0.0 > -0.3 should be bullish"
    assert result[4] == 1, "1.0 > -0.3 should be bullish"


def test_all_zero_data(analyzer):
    """All zeros in data -> no crossover signals"""
    data = np.array([0.0, 0.0, 0.0, 0.0, 0.0])
    result = analyzer._detect_crossover(data)
    assert np.sum(np.abs(result)) == 0, "All zeros should produce no signals"


def test_very_small_values(analyzer):
    """Very small values near zero -> should still work"""
    data = np.array([1e-10, -1e-10, 1e-10, -1e-10, 1e-10])
    result = analyzer._detect_crossover(data)
    assert np.count_nonzero(result) == 4, "Should detect crosses with very small values"


# Main test execution
if __name__ == "__main__":
    print("="*60)
    print("Running Volume Analyzer Unit Tests")
    print("="*60)
    print()

    runner = TestRunner()

    # Crossover Detection Tests (8 tests)
    print("TestCrossoverDetection:")
    runner.run_test(test_bullish_crossover, "test_bullish_crossover")
    runner.run_test(test_bearish_crossover, "test_bearish_crossover")
    runner.run_test(test_no_crossover, "test_no_crossover")
    runner.run_test(test_multiple_crossovers, "test_multiple_crossovers")
    runner.run_test(test_touch_at_zero, "test_touch_at_zero")
    runner.run_test(test_cross_from_zero, "test_cross_from_zero")
    runner.run_test(test_negative_to_positive_cross, "test_negative_to_positive_cross")
    runner.run_test(test_cross_from_positive_to_negative, "test_cross_from_positive_to_negative")
    print()

    # State Extraction Tests (9 tests)
    print("TestStateExtraction:")
    runner.run_test(test_state_above_threshold, "test_state_above_threshold")
    runner.run_test(test_state_below_threshold, "test_state_below_threshold")
    runner.run_test(test_state_at_threshold, "test_state_at_threshold")
    runner.run_test(test_state_cross_zero_type, "test_state_cross_zero_type")
    runner.run_test(test_state_non_cross_zero_type, "test_state_non_cross_zero_type")
    runner.run_test(test_state_all_neutral, "test_state_all_neutral")
    runner.run_test(test_state_high_threshold, "test_state_high_threshold")
    runner.run_test(test_state_empty_config, "test_state_empty_config")
    print()

    # Parameter Generation Tests (7 tests)
    print("TestParameterGeneration:")
    runner.run_test(test_empty_param_ranges, "test_empty_param_ranges")
    runner.run_test(test_single_parameter, "test_single_parameter")
    runner.run_test(test_single_parameter_step_1, "test_single_parameter_step_1")
    runner.run_test(test_large_range_with_step, "test_large_range_with_step")
    runner.run_test(test_single_value_range, "test_single_value_range")
    runner.run_test(test_invalid_not_list, "test_invalid_not_list")
    runner.run_test(test_invalid_wrong_length, "test_invalid_wrong_length")
    print()

    # Signal Scoring Tests (10 tests)
    print("TestSignalScoring:")
    runner.run_test(test_perfect_long_signal, "test_perfect_long_signal")
    runner.run_test(test_perfect_short_signal, "test_perfect_short_signal")
    runner.run_test(test_losing_long_signal, "test_losing_long_signal")
    runner.run_test(test_multiple_signals_mixed_results, "test_multiple_signals_mixed_results")
    runner.run_test(test_no_signals, "test_no_signals")
    runner.run_test(test_signal_at_end_insufficient_data, "test_signal_at_end_insufficient_data")
    runner.run_test(test_score_metrics_completeness, "test_score_metrics_completeness")
    runner.run_test(test_signal_weighted_score_increases_with_signals, "test_signal_weighted_score_increases_with_signals")
    runner.run_test(test_opportunity_score, "test_opportunity_score")
    runner.run_test(test_total_score, "test_total_score")
    print()

    # Edge Cases Tests (8 tests)
    print("TestEdgeCases:")
    runner.run_test(test_empty_crossover_data, "test_empty_crossover_data")
    runner.run_test(test_single_crossover_value, "test_single_crossover_value")
    runner.run_test(test_empty_state_data, "test_empty_state_data")
    runner.run_test(test_zero_forward_bars, "test_zero_forward_bars")
    runner.run_test(test_nan_handling_in_crossover, "test_nan_handling_in_crossover")
    runner.run_test(test_negative_threshold_in_state, "test_negative_threshold_in_state")
    runner.run_test(test_all_zero_data, "test_all_zero_data")
    runner.run_test(test_very_small_values, "test_very_small_values")
    print()

    runner.print_summary()

    # Exit with appropriate code
    sys.exit(0 if runner.failed == 0 else 1)
