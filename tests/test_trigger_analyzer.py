"""
Unit tests for Trigger Analyzer signal generation logic
Tests signal detection, scoring, and parameter generation
"""
import pytest
import numpy as np
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.main_trigger_analyzer import TriggerAnalyzer


@pytest.fixture
def analyzer():
    """Create a TriggerAnalyzer instance with minimal config"""
    # Create a minimal config in-memory for testing
    return TriggerAnalyzer()


class TestSignalDetection:
    """Tests for the _detect_signals implementation"""

    def test_cross_zero_bullish(self, analyzer):
        """Indicator crosses above zero -> long signal"""
        data = np.array([-0.1, -0.5, -0.2, 0.1, 0.5, 0.3])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._detect_signals(data, config)

        assert result[0] == 0, "No signal at start (no previous value)"
        assert result[3] == 1, "Should detect bullish cross at index 3"
        assert np.sum(result) == 1, "Only one bullish signal expected"

    def test_cross_zero_bearish(self, analyzer):
        """Indicator crosses below zero -> short signal"""
        data = np.array([0.1, 0.5, 0.2, -0.1, -0.5, -0.3])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._detect_signals(data, config)

        assert result[0] == 0, "No signal at start"
        assert result[3] == -1, "Should detect bearish cross at index 3"
        assert np.sum(result) == -1, "Only one bearish signal expected"

    def test_cross_zero_with_threshold(self, analyzer):
        """Cross zero with non-zero threshold"""
        # Crosses above 0.5
        data = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 0.7])
        config = {'signal_type': 'cross_zero', 'threshold': 0.5}

        result = analyzer._detect_signals(data, config)

        assert result[3] == 1, "Should detect cross above threshold 0.5 at index 3"

    def test_cross_zero_negative_threshold(self, analyzer):
        """Cross level with negative threshold (using cross_level)"""
        # Crosses below -0.3
        data = np.array([0.0, -0.1, -0.2, -0.4, -0.6, -0.5])
        config = {'signal_type': 'cross_level', 'threshold': -0.3}

        result = analyzer._detect_signals(data, config)

        assert result[3] == -1, "Should detect cross below threshold -0.3 at index 3"

    def test_cross_level_bullish(self, analyzer):
        """Indicator crosses above level -> long signal"""
        data = np.array([0.0, 60.0, 65.0, 72.0, 78.0, 75.0])
        config = {'signal_type': 'cross_level', 'threshold': 70.0}

        result = analyzer._detect_signals(data, config)

        assert result[3] == 1, "Should detect bullish cross above 70 at index 3"

    def test_cross_level_bearish(self, analyzer):
        """Indicator crosses below level -> short signal"""
        data = np.array([0.0, 80.0, 75.0, 68.0, 62.0, 65.0])
        config = {'signal_type': 'cross_level', 'threshold': 70.0}

        result = analyzer._detect_signals(data, config)

        assert result[3] == -1, "Should detect bearish cross below 70 at index 3"

    def test_no_cross(self, analyzer):
        """Indicator stays above/below -> no signals"""
        data = np.array([1.0, 1.5, 2.0, 2.5, 3.0, 3.5])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._detect_signals(data, config)

        assert np.sum(np.abs(result)) == 0, "No crosses should be detected (stays above zero)"

    def test_multiple_crosses(self, analyzer):
        """Indicator crosses multiple times -> multiple signals"""
        # Oscillates around zero
        data = np.array([0.0, 1.0, -1.0, 1.0, -1.0, 0.5])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._detect_signals(data, config)

        assert result[1] == 1, "Bullish cross at index 1"
        assert result[2] == -1, "Bearish cross at index 2"
        assert result[3] == 1, "Bullish cross at index 3"
        assert result[4] == -1, "Bearish cross at index 4"
        assert result[5] == 1, "Bullish cross at index 5"
        assert np.count_nonzero(result) == 5, "Five signals expected"


class TestSignalScoring:
    """Tests for the _score_signals implementation"""

    def test_perfect_long_signal(self, analyzer):
        """Long signal with continuous upward movement -> high score"""
        # 20 bars
        signals = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        close = np.linspace(100, 120, 20)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 1, "Should score 1 signal"
        assert result['win_rate'] == 1.0, "Should have 100% win rate (perfect upward movement)"
        assert result['average_score'] > 0, "Should have positive score"
        assert result['avg_duration'] > 0.5, "Should have high duration score"

    def test_perfect_short_signal(self, analyzer):
        """Short signal with continuous downward movement -> high score"""
        signals = np.array([0, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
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
        signals = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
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
        signals = np.array([0, 1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 0])
        close = np.array([
            100.0, 101.0, 102.0, 103.0, 104.0, 105.0,  # Winner 1
            106.0, 105.0, 104.0, 103.0, 102.0,  # Winner 2 (short)
            101.0, 100.0, 99.0, 98.0  # Loser 3 (long but goes down)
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

    def test_signal_at_end(self, analyzer):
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

        # Check all expected keys
        expected_keys = [
            'signal_count', 'average_score', 'win_rate', 'avg_duration',
            'avg_magnitude', 'signal_weighted_score', 'opportunity_score', 'total_score'
        ]
        for key in expected_keys:
            assert key in result, f"Missing expected key: {key}"

    def test_signal_weighted_score_increases_with_signals(self, analyzer):
        """More signals with same quality -> higher signal-weighted score"""
        # Single signal
        signals_single = np.zeros(30, dtype=int)
        signals_single[1] = 1

        # Multiple signals with similar quality
        signals_multi = np.zeros(30, dtype=int)
        signals_multi[1] = 1
        signals_multi[5] = 1
        signals_multi[10] = 1

        close = np.linspace(100, 130, 30)
        high = close + 0.5
        low = close - 0.5
        forward_bars = 14

        result_single = analyzer._score_signals(signals_single, close, high, low, forward_bars)
        result_multi = analyzer._score_signals(signals_multi, close, high, low, forward_bars)

        assert result_multi['signal_weighted_score'] > result_single['signal_weighted_score'], \
            "Signal-weighted score should increase with more signals"


class TestParameterGeneration:
    """Tests for the _generate_param_sets implementation"""

    def test_empty_param_ranges(self, analyzer):
        """Empty param ranges -> return single empty dict"""
        param_ranges = {}

        result = analyzer._generate_param_sets(param_ranges)

        assert result == [{}], "Should return single empty dict"

    def test_single_parameter(self, analyzer):
        """Single parameter with range -> generate all values"""
        param_ranges = {'period': [10, 20, 5]}  # min, max, step

        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 3, "Should generate 3 param sets (10, 15, 20)"
        assert result[0] == {'period': 10}, "First param set incorrect"
        assert result[1] == {'period': 15}, "Second param set incorrect"
        assert result[2] == {'period': 20}, "Third param set incorrect"

    def test_single_parameter_step_1(self, analyzer):
        """Single parameter with step=1 -> generate all values"""
        param_ranges = {'period': [5, 8, 1]}  # min, max, step

        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 4, "Should generate 4 param sets (5, 6, 7, 8)"
        assert result[0] == {'period': 5}
        assert result[-1] == {'period': 8}

    def test_single_parameter_large_range(self, analyzer):
        """Single parameter with large range -> generate many values"""
        param_ranges = {'period': [10, 50, 10]}  # min, max, step

        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 5, "Should generate 5 param sets (10, 20, 30, 40, 50)"
        expected_values = [10, 20, 30, 40, 50]
        actual_values = [p['period'] for p in result]
        assert actual_values == expected_values, "Generated values incorrect"

    def test_single_parameter_min_equals_max(self, analyzer):
        """Single parameter where min equals max -> single value"""
        param_ranges = {'period': [14, 14, 1]}

        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 1, "Should generate single param set"
        assert result[0] == {'period': 14}, "Param set incorrect"

    def test_invalid_range_not_list(self, analyzer):
        """Invalid range format -> return empty dict"""
        param_ranges = {'period': 'invalid'}  # Should be a list

        result = analyzer._generate_param_sets(param_ranges)

        # When invalid format, should return single empty dict
        assert result == [{}], "Should handle invalid range gracefully"

    def test_invalid_range_wrong_length(self, analyzer):
        """Range with 2 elements -> treated as direct list of values"""
        param_ranges = {'period': [10, 20]}  # Interpreted as list of values [10, 20]

        result = analyzer._generate_param_sets(param_ranges)

        # Should generate 2 param sets
        assert len(result) == 2, "Should treat as direct list of 2 values"
        assert result[0] == {'period': 10}
        assert result[1] == {'period': 20}


class TestEdgeCases:
    """Tests for edge cases and boundary conditions"""

    def test_empty_data(self, analyzer):
        """Empty indicator data -> no signals"""
        data = np.array([])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._detect_signals(data, config)

        assert len(result) == 0, "Empty data should produce empty signals"

    def test_single_value_data(self, analyzer):
        """Single data point -> no signals (need at least 2 for cross)"""
        data = np.array([1.5])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._detect_signals(data, config)

        assert result[0] == 0, "Single value cannot produce cross signal"

    def test_nan_handling(self, analyzer):
        """Data with NaN values -> should not crash"""
        data = np.array([0.0, 0.5, np.nan, -0.5, 0.0])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        # Should not raise exception
        result = analyzer._detect_signals(data, config)

        # NaN comparison produces False, so no signal at index 2
        assert result[2] == 0, "NaN value should not produce signal"

    def test_zero_forward_bars(self, analyzer):
        """Zero forward bars in scoring -> no signals scored"""
        signals = np.array([0, 1, 0, 0, 0])
        close = np.array([100.0, 101.0, 102.0, 103.0, 104.0])
        high = close + 0.5
        low = close - 0.5
        forward_bars = 0

        result = analyzer._score_signals(signals, close, high, low, forward_bars)

        assert result['signal_count'] == 0, "No signals should be scored with 0 forward bars"

    def test_negative_values_in_data(self, analyzer):
        """Indicator with all negative values -> signals still work"""
        data = np.array([-2.0, -1.5, -0.5, 0.5, 1.5])
        config = {'signal_type': 'cross_zero', 'threshold': 0.0}

        result = analyzer._detect_signals(data, config)

        assert result[3] == 1, "Should detect cross from negative to positive"
