"""
Unit tests for Volume Analyzer signal generation logic
Tests crossover detection, state extraction, parameter generation, and signal scoring
"""
import pytest
import numpy as np
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.main_volume_analyzer import VolumeAnalyzer


@pytest.fixture
def analyzer():
    """Create a VolumeAnalyzer instance with minimal config"""
    return VolumeAnalyzer()


class TestCrossoverDetection:
    """Tests for the _detect_crossover implementation"""

    def test_bullish_crossover(self, analyzer):
        """Indicator crosses above zero -> long signal"""
        # Start negative to avoid initial crossover
        data = np.array([-0.5, -0.5, -0.2, 0.1, 0.5, 0.3])

        result = analyzer._detect_crossover(data)

        assert result[0] == 0, "No signal at start (no previous value)"
        assert result[3] == 1, "Should detect bullish cross at index 3"
        assert np.sum(result) == 1, "Only one bullish signal expected"

    def test_bearish_crossover(self, analyzer):
        """Indicator crosses below zero -> short signal"""
        # Start positive to avoid initial crossover
        data = np.array([0.5, 0.5, 0.2, -0.1, -0.5, -0.3])

        result = analyzer._detect_crossover(data)

        assert result[0] == 0, "No signal at start"
        assert result[3] == -1, "Should detect bearish cross at index 3"
        assert np.sum(result) == -1, "Only one bearish signal expected"

    def test_no_crossover(self, analyzer):
        """Indicator stays positive -> no signals"""
        data = np.array([1.0, 1.5, 2.0, 2.5, 3.0, 3.5])

        result = analyzer._detect_crossover(data)

        assert np.sum(np.abs(result)) == 0, "No crosses should be detected (stays above zero)"

    def test_multiple_crossovers(self, analyzer):
        """Indicator oscillates around zero -> multiple signals"""
        data = np.array([0.0, 1.0, -1.0, 1.0, -1.0, 0.5])

        result = analyzer._detect_crossover(data)

        assert result[1] == 1, "Bullish cross at index 1"
        assert result[2] == -1, "Bearish cross at index 2"
        assert result[3] == 1, "Bullish cross at index 3"
        assert result[4] == -1, "Bearish cross at index 4"
        # -1 -> 0.5 is also a cross (index 5)
        assert np.count_nonzero(result) == 5, "Five signals expected"

    def test_touch_at_zero(self, analyzer):
        """Indicator touches zero without crossing -> no signal"""
        data = np.array([0.0, 1.0, 0.0, 1.0, 0.0, 1.0])

        result = analyzer._detect_crossover(data)

        # Touching zero from above doesn't count as cross (need <= 0 to > 0)
        assert result[2] == 0, "Touch from above should not signal"
        assert result[3] == 1, "Cross from zero to positive should signal"

    def test_cross_from_zero(self, analyzer):
        """Starting at zero then positive -> bullish signal"""
        data = np.array([0.0, 0.0, 0.5, 1.0, 1.5, 2.0])

        result = analyzer._detect_crossover(data)

        assert result[2] == 1, "Cross from 0 to 0.5 should trigger at index 2"

    def test_negative_to_positive_cross(self, analyzer):
        """Cross from negative to positive -> bullish signal"""
        data = np.array([-1.5, -1.0, -0.5, 0.5, 1.0, 1.5])

        result = analyzer._detect_crossover(data)

        assert result[3] == 1, "Should detect cross at index 3"

    def test_cross_from_positive_to_negative(self, analyzer):
        """Cross from positive to negative -> bearish signal"""
        data = np.array([1.5, 1.0, 0.5, -0.5, -1.0, -1.5])

        result = analyzer._detect_crossover(data)

        assert result[3] == -1, "Should detect bearish cross at index 3"


class TestStateExtraction:
    """Tests for the _get_state implementation"""

    def test_state_above_threshold(self, analyzer):
        """Data above threshold -> bullish state"""
        data = np.array([0.5, 0.3, 0.5, 0.7, 0.4, 0.2])
        config = {'threshold': 0.25}

        result = analyzer._get_state(data, config)

        assert result[0] == 1, "0.5 should be bullish (above threshold)"
        assert result[1] == 1, "0.3 should be bullish"
        assert result[2] == 1, "0.5 should be bullish"
        assert result[3] == 1, "0.7 should be bullish"

    def test_state_below_threshold(self, analyzer):
        """Data below threshold -> bearish state"""
        data = np.array([0.0, -0.3, -0.5, -0.7, -0.4, -0.2])
        config = {'threshold': 0.0}

        result = analyzer._get_state(data, config)

        assert result[0] == 0, "Zero value should be neutral (at threshold)"
        assert result[1] == -1, "-0.3 should be bearish"
        assert result[2] == -1, "-0.5 should be bearish"

    def test_state_at_threshold(self, analyzer):
        """Data at threshold boundary -> neutral state"""
        data = np.array([0.0, 0.5, 0.5, 0.5, 0.3, 0.7])
        config = {'threshold': 0.5}

        result = analyzer._get_state(data, config)

        # At threshold (0.5), not > 0.5, so not bullish
        # Not < 0.5, so not bearish
        assert result[1] == 0, "Value at threshold should be neutral"
        assert result[2] == 0, "Value at threshold should be neutral"
        assert result[4] == -1, "0.3 < 0.5 should be bearish"
        assert result[5] == 1, "0.7 > 0.5 should be bullish"

    def test_state_cross_zero_type(self, analyzer):
        """cross_zero signal type uses -threshold for bearish"""
        data = np.array([0.0, 0.5, 0.0, -0.5, 0.0, 0.5])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._get_state(data, config)

        assert result[0] == 0, "Zero at threshold is neutral"
        assert result[1] == 1, "Positive is bullish"
        assert result[2] == 0, "Zero is neutral"
        # For cross_zero: data < -threshold (data < 0) -> bearish
        assert result[3] == -1, "Negative should be bearish"

    def test_state_non_cross_zero_type(self, analyzer):
        """Non-cross-zero type uses threshold for bearish"""
        data = np.array([0.0, 0.5, 0.3, 0.1, -0.1, -0.3])
        config = {'signal_type': 'other', 'threshold': 0.2}

        result = analyzer._get_state(data, config)

        # For non-cross-zero: data < threshold -> bearish
        assert result[0] == -1, "0.0 < 0.2 should be bearish"
        assert result[1] == 1, "0.5 > 0.2 should be bullish"
        assert result[2] == 1, "0.3 > 0.2 should be bullish"
        assert result[3] == -1, "0.1 < 0.2 should be bearish"

    def test_state_all_neutral(self, analyzer):
        """All data exactly at threshold -> all neutral"""
        data = np.array([0.5, 0.5, 0.5, 0.5, 0.5])
        config = {'threshold': 0.5}

        result = analyzer._get_state(data, config)

        assert np.all(result == 0), "All values at threshold should be neutral"

    def test_state_high_threshold(self, analyzer):
        """High threshold with low values -> mostly bearish"""
        data = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
        config = {'threshold': 1.0}

        result = analyzer._get_state(data, config)

        # All values below threshold 1.0
        assert np.all(result == -1), "All values below high threshold should be bearish"

    def test_state_empty_config(self, analyzer):
        """Empty config dict -> uses default threshold 0.0"""
        data = np.array([0.5, -0.5, 0.3, -0.3])
        config = {}

        result = analyzer._get_state(data, config)

        assert result[0] == 1, "0.5 > 0 should be bullish"
        assert result[1] == -1, "-0.5 < 0 should be bearish"


class TestParameterGeneration:
    """Tests for the _generate_params implementation"""

    def test_empty_param_ranges(self, analyzer):
        """Empty param ranges -> return single empty dict"""
        ranges = {}

        result = analyzer._generate_params(ranges)

        assert result == [{}], "Should return single empty dict"

    def test_single_parameter(self, analyzer):
        """Single parameter with range -> generate all values"""
        ranges = {'period': [10, 20, 5]}  # min, max, step

        result = analyzer._generate_params(ranges)

        assert len(result) == 3, "Should generate 3 param sets (10, 15, 20)"
        assert result[0] == {'period': 10}, "First param set incorrect"
        assert result[1] == {'period': 15}, "Second param set incorrect"
        assert result[2] == {'period': 20}, "Third param set incorrect"

    def test_single_parameter_step_1(self, analyzer):
        """Single parameter with step=1 -> generate all values"""
        ranges = {'period': [5, 8, 1]}  # min, max, step

        result = analyzer._generate_params(ranges)

        assert len(result) == 4, "Should generate 4 param sets (5, 6, 7, 8)"
        assert result[0] == {'period': 5}
        assert result[-1] == {'period': 8}

    def test_large_range_with_step(self, analyzer):
        """Large parameter range with step 10"""
        ranges = {'ma_period': [20, 50, 10]}

        result = analyzer._generate_params(ranges)

        assert len(result) == 4, "Should generate 4 param sets (20, 30, 40, 50)"
        expected_values = [20, 30, 40, 50]
        actual_values = [p['ma_period'] for p in result]
        assert actual_values == expected_values, "Generated values incorrect"

    def test_single_value_range(self, analyzer):
        """Parameter with min equals max -> single value"""
        ranges = {'period': [14, 14, 1]}

        result = analyzer._generate_params(ranges)

        assert len(result) == 1, "Should generate single param set"
        assert result[0] == {'period': 14}, "Param set incorrect"

    def test_invalid_not_list(self, analyzer):
        """Invalid range format (not a list) -> return empty dict"""
        ranges = {'period': 'invalid'}

        result = analyzer._generate_params(ranges)

        assert result == [{}], "Should handle invalid format gracefully"

    def test_invalid_wrong_length(self, analyzer):
        """Range with wrong number of elements -> return literal list"""
        ranges = {'period': [10, 20]}  # Should have 3 elements, but treated as literals

        result = analyzer._generate_params(ranges)

        # The logic treats non-3-element lists as literal value lists
        assert len(result) == 2, "Should generate 2 param sets from literal list"
        assert result[0] == {'period': 10}
        assert result[1] == {'period': 20}

    def test_multiple_parameters(self, analyzer):
        """Multiple parameter ranges -> generates combinations"""
        ranges = {
            'period': [10, 14, 2],  # 10, 12, 14
            'multiplier': [1.5, 2.0, 0.5]  # 1.5, 2.0
        }

        result = analyzer._generate_params(ranges)

        # Implementation generates combinations (Cartesian product)
        assert len(result) == 3 * 2, "Should generate 6 param combinations (3 periods * 2 multipliers)"
        # Each result should have both keys
        for param_set in result:
            assert len(param_set) == 2, "Each param set should have both parameters"
            assert 'period' in param_set
            assert 'multiplier' in param_set


class TestSignalScoring:
    """Tests for the _score_signals implementation"""

    def test_perfect_long_signal(self, analyzer):
        """Long signal with continuous upward movement -> high positive score"""
        # Ensure enough data points for forward_bars.
        # With forward_bars=14, we need len > index + 14.
        # Signal at index 1 -> need > 15 points.
        signals = np.zeros(20, dtype=int)
        signals[1] = 1

        close = np.linspace(100, 120, 20)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 1, "Should score 1 signal"
        assert result['win_rate'] == 1.0, "Should have 100% win rate (perfect upward movement)"
        assert result['average_score'] > 0, "Should have positive score"
        assert 'signal_weighted_score' in result, "Should include signal_weighted_score"

    def test_perfect_short_signal(self, analyzer):
        """Short signal with continuous downward movement -> high positive score"""
        signals = np.zeros(20, dtype=int)
        signals[1] = -1

        close = np.linspace(100, 80, 20)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 1, "Should score 1 signal"
        assert result['win_rate'] == 1.0, "Should have 100% win rate (perfect downward movement)"
        assert result['average_score'] > 0, "Should have positive score"

    def test_losing_long_signal(self, analyzer):
        """Long signal but price drops -> negative score"""
        signals = np.zeros(20, dtype=int)
        signals[1] = 1

        close = np.linspace(100, 80, 20)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 1, "Should score 1 signal"
        assert result['win_rate'] == 0.0, "Should have 0% win rate (price went against signal)"
        assert result['average_score'] < 0, "Should have negative score"

    def test_multiple_signals_mixed_results(self, analyzer):
        """Multiple signals with mixed outcomes -> weighted metrics"""
        # 3 signals: 2 winners, 1 loser
        # Extend data to ensure forward_bars doesn't clip
        signals = np.array([0, 1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0])
        close = np.array([
            100.0, 101.0, 102.0, 103.0, 104.0, 105.0,  # Winner 1
            106.0, 105.0, 104.0, 103.0, 102.0,  # Winner 2 (short)
            101.0, 100.0, 99.0, 98.0, # Loser 3
            98.0, 98.0, 98.0, 98.0, 98.0 # Padding
        ])
        high = close + 0.5
        low = close - 0.5
        forward_bars = 3  # Shorter forward for this test

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 3, "Should score 3 signals"
        assert 0.3 < result['win_rate'] < 0.7, "Should have mixed win rate (2/3 ≈ 66%)"

    def test_no_signals(self, analyzer):
        """No signals -> return zero metrics"""
        signals = np.zeros(20, dtype=int)
        close = np.linspace(100, 120, 20)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 0, "No signals to score"
        assert result['average_score'] == 0, "Average score should be 0"

    def test_signal_at_end_insufficient_data(self, analyzer):
        """Signal near end with insufficient forward bars -> not scored"""
        # Signal at index 18 with only 1 forward bar available
        signals = np.zeros(20, dtype=int)
        signals[18] = 1
        close = np.linspace(100, 120, 20)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14  # Need 14 bars, only 1 available

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 0, "Signal should not be scored (insufficient forward data)"

    def test_score_metrics_completeness(self, analyzer):
        """Verify all expected metrics are present in score dict"""
        signals = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        close = np.linspace(100, 114, 15)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        # Check all expected keys for volume analyzer
        expected_keys = [
            'signal_count', 'average_score', 'win_rate',
            'signal_weighted_score', 'opportunity_score', 'total_score'
        ]
        for key in expected_keys:
            assert key in result, f"Missing expected key: {key}"

    def test_signal_weighted_score_increases_with_signals(self, analyzer):
        """More signals with same quality -> higher signal-weighted score"""
        # Extend to 30 points
        close = np.linspace(100, 130, 30)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        # Single signal
        signals_single = np.zeros(30, dtype=int)
        signals_single[1] = 1

        # Multiple signals
        signals_multi = np.zeros(30, dtype=int)
        signals_multi[1] = 1
        signals_multi[5] = 1
        signals_multi[10] = 1

        result_single = analyzer._score_signals(signals_single, close, high, low, forward_bars)
        result_multi = analyzer._score_signals(signals_multi, close, high, low, forward_bars)

        assert result_multi['signal_weighted_score'] > result_single['signal_weighted_score'], \
            "Signal-weighted score should increase with more signals"

    def test_opportunity_score(self, analyzer):
        """Opportunity score combines win rate and signal count"""
        # High win rate, few signals
        signals_high_wr = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        # Lower win rate, more signals
        signals_more = np.array([0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0])

        close = np.linspace(100, 114, 15)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result_high_wr = analyzer._score_signals(signals_high_wr, close, high, low, forward_bars)
        result_more = analyzer._score_signals(signals_more, close, high, low, forward_bars)

        # Opportunity score = win_rate * signal_count
        expected_high_wr = result_high_wr['win_rate'] * result_high_wr['signal_count']
        expected_more = result_more['win_rate'] * result_more['signal_count']

        assert result_high_wr['opportunity_score'] == expected_high_wr, \
            "Opportunity score calculation incorrect"
        assert result_more['opportunity_score'] == expected_more, \
            "Opportunity score calculation incorrect"

    def test_total_score(self, analyzer):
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


class TestEdgeCases:
    """Tests for edge cases and boundary conditions"""

    def test_empty_crossover_data(self, analyzer):
        """Empty indicator data -> no crossover signals"""
        data = np.array([])

        result = analyzer._detect_crossover(data)

        assert len(result) == 0, "Empty data should produce empty signals"

    def test_single_crossover_value(self, analyzer):
        """Single data point -> no crossover (need at least 2)"""
        data = np.array([1.5])

        result = analyzer._detect_crossover(data)

        assert result[0] == 0, "Single value cannot produce crossover signal"

    def test_empty_state_data(self, analyzer):
        """Empty data for state extraction -> empty state array"""
        data = np.array([])
        config = {'threshold': 0.0}

        result = analyzer._get_state(data, config)

        assert len(result) == 0, "Empty data should produce empty state"

    def test_zero_forward_bars(self, analyzer):
        """Zero forward bars in scoring -> no signals scored"""
        signals = np.array([0, 1, 0, 0, 0])
        close = np.array([100.0, 101.0, 102.0, 103.0, 104.0])
        high = close + 0.5
        low = close - 0.5
        forward_bars = 0

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        # With forward_bars=0, loop range is len(signals) - 0 = 5
        # But loop uses range(len(signals) - forward_bars) = range(5)
        # Then slices close[i+1:i+1+forward_bars] = close[i+1:i+1] = empty
        # So no signals get scored
        assert result['signal_count'] == 0, "No signals should be scored with 0 forward bars"

    def test_nan_handling_in_crossover(self, analyzer):
        """Data with NaN values -> should not crash"""
        data = np.array([0.0, 0.5, np.nan, -0.5, 0.0])

        # Should not raise exception
        result = analyzer._detect_crossover(data)

        # NaN comparison produces False, so behavior depends on NaN position
        assert len(result) == len(data), "Result should match input length"

    def test_negative_threshold_in_state(self, analyzer):
        """Negative threshold value"""
        data = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
        config = {'threshold': -0.3}

        result = analyzer._get_state(data, config)

        assert result[0] == -1, "-1.0 < -0.3 should be bearish"
        assert result[2] == 1, "0.0 > -0.3 should be bullish"
        assert result[4] == 1, "1.0 > -0.3 should be bullish"

    def test_all_zero_data(self, analyzer):
        """All zeros in data -> no crossover signals"""
        data = np.array([0.0, 0.0, 0.0, 0.0, 0.0])

        result = analyzer._detect_crossover(data)

        assert np.sum(np.abs(result)) == 0, "All zeros should produce no signals"

    def test_very_small_values(self, analyzer):
        """Very small values near zero -> should still work"""
        data = np.array([1e-10, -1e-10, 1e-10, -1e-10, 1e-10])

        result = analyzer._detect_crossover(data)

        assert np.count_nonzero(result) == 4, "Should detect crosses with very small values"
