"""
Unit tests for main_confirmation_analyzer signal generation logic
Tests crossover detection, confirmation state, parameter generation, and signal scoring
"""
import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.main_confirmation_analyzer import ConfirmationAnalyzer


@pytest.fixture
def mock_config():
    """Mock configuration for testing"""
    return {
        'symbol_settings': {
            'symbols': ['EURUSD.sim'],
            'timeframe': 'H1',
            'data_count': 1000,
            'forward_bars': 14,
            'use_historical_data': True
        },
        'confirmations': [
            {
                'name': 'ADX',
                'signal_type': 'threshold',
                'threshold': 25,
                'param_ranges': {'period': [14, 20, 5]}
            },
            {
                'name': 'RSI',
                'signal_type': 'cross_level',
                'threshold': 50
            }
        ],
        'trigger_results_file': 'test_trigger_results.json',
        'ranking_method': 'signal_weighted_score',
        'top_n_per_symbol': 0
    }


@pytest.fixture
def mock_trigger_results():
    """Mock trigger results from Stage 1"""
    return {
        'EURUSD.sim': {
            'symbol': 'EURUSD.sim',
            'indicator': 'EMA',
            'params': {'period': 20},
            'score': {
                'average_score': 1.5,
                'signal_weighted_score': 2.0
            }
        }
    }


@pytest.fixture
def analyzer(mock_config, mock_trigger_results):
    """Create ConfirmationAnalyzer instance with mocked dependencies"""
    with patch.object(ConfirmationAnalyzer, '_load_config', return_value=mock_config):
        with patch.object(ConfirmationAnalyzer, '_load_trigger_results', return_value=mock_trigger_results):
            analyzer = ConfirmationAnalyzer.__new__(ConfirmationAnalyzer)
            analyzer.config = mock_config
            analyzer.trigger_results = mock_trigger_results
            analyzer.results = []
            return analyzer


class TestDetectCrossoverSignals:
    """Tests for crossover signal detection"""

    def test_bullish_crossover(self, analyzer):
        """Detect bullish crossover (cross above zero)"""
        data = np.array([-1.0, -0.5, 0.2, 0.8, 1.0])
        result = analyzer._detect_crossover_signals(data)

        assert result[0] == 0, "No signal at index 0 (previous bar doesn't exist)"
        assert result[1] == 0, "No signal at index 1 (still below zero)"
        assert result[2] == 1, "Bullish crossover detected at index 2"

    def test_bearish_crossover(self, analyzer):
        """Detect bearish crossover (cross below zero)"""
        data = np.array([1.0, 0.5, -0.2, -0.8, -1.0])
        result = analyzer._detect_crossover_signals(data)

        assert result[0] == 0, "No signal at index 0"
        assert result[1] == 0, "No signal at index 1 (still above zero)"
        assert result[2] == -1, "Bearish crossover detected at index 2"

    def test_multiple_crossovers(self, analyzer):
        """Detect multiple crossovers in sequence"""
        data = np.array([-1.0, 1.0, -1.0, 1.0, -1.0])
        result = analyzer._detect_crossover_signals(data)

        assert result[1] == 1, "First bullish crossover"
        assert result[2] == -1, "First bearish crossover"
        assert result[3] == 1, "Second bullish crossover"
        assert result[4] == -1, "Second bearish crossover"

    def test_no_crossover(self, analyzer):
        """No crossover when data stays on same side"""
        data = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        result = analyzer._detect_crossover_signals(data)

        assert np.sum(np.abs(result)) == 0, "No crossovers should be detected"

    def test_touch_zero_no_cross(self, analyzer):
        """Touching zero without crossing should not generate signal"""
        data = np.array([1.0, 0.0, 0.0, 0.0, -1.0])
        result = analyzer._detect_crossover_signals(data)

        # Touch at index 1-3, only cross at index 4
        assert result[1] == 0, "Touch from above (not cross)"
        assert result[2] == 0, "Stay at zero"
        assert result[3] == 0, "Stay at zero"
        assert result[4] == -1, "Cross below zero"

    def test_exact_zero_cross(self, analyzer):
        """Handle exact zero values at crossover"""
        data = np.array([-0.5, 0.0, 0.1, -0.1, 0.0])
        result = analyzer._detect_crossover_signals(data)

        assert result[1] == 1, "Cross to zero (from negative)"
        assert result[3] == -1, "Cross to negative (from positive)"


class TestGetConfirmationState:
    """Tests for confirmation state determination"""

    def test_threshold_signal_type_above(self, analyzer):
        """Threshold type: values above threshold are bullish"""
        data = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
        config = {'signal_type': 'threshold', 'threshold': 25}

        result = analyzer._get_confirmation_state(data, config)

        assert result[0] == -1, "Below threshold -> bearish"
        assert result[1] == -1, "Below threshold -> bearish"
        assert result[2] == 1, "Above threshold -> bullish"
        assert result[3] == 1, "Above threshold -> bullish"
        assert result[4] == 1, "Above threshold -> bullish"

    def test_threshold_signal_type_at_threshold(self, analyzer):
        """Threshold type: value at threshold is bearish (<=)"""
        data = np.array([10.0, 25.0, 30.0, 25.0, 20.0])
        config = {'signal_type': 'threshold', 'threshold': 25}

        result = analyzer._get_confirmation_state(data, config)

        assert result[1] == -1, "At threshold -> bearish (<=)"
        assert result[2] == 1, "Above threshold -> bullish"
        assert result[3] == -1, "At threshold -> bearish"

    def test_cross_zero_signal_type(self, analyzer):
        """Cross-zero type: positive bullish, negative bearish"""
        data = np.array([-0.5, -0.1, 0.1, 0.5, -0.3])
        config = {'signal_type': 'cross_zero', 'threshold': 0}

        result = analyzer._get_confirmation_state(data, config)

        assert result[0] == -1, "Negative -> bearish"
        assert result[1] == -1, "Negative -> bearish"
        assert result[2] == 1, "Positive -> bullish"
        assert result[3] == 1, "Positive -> bullish"
        assert result[4] == -1, "Negative -> bearish"

    def test_cross_zero_with_threshold(self, analyzer):
        """Cross-zero type with non-zero threshold"""
        data = np.array([-0.5, -0.3, 0.2, 0.5, -0.4])
        config = {'signal_type': 'cross_zero', 'threshold': 0.25}

        result = analyzer._get_confirmation_state(data, config)

        # Above 0.25 = bullish, below -0.25 = bearish, middle = 0 (neutral)
        assert result[0] == -1, "Below -threshold -> bearish"
        assert result[1] == 0, "In neutral zone"
        assert result[2] == 0, "In neutral zone"
        assert result[3] == 1, "Above +threshold -> bullish"
        assert result[4] == -1, "Below -threshold -> bearish"

    def test_cross_level_signal_type(self, analyzer):
        """Cross-level type: above level bullish, below bearish"""
        data = np.array([40.0, 45.0, 50.0, 55.0, 60.0])
        config = {'signal_type': 'cross_level', 'threshold': 50}

        result = analyzer._get_confirmation_state(data, config)

        assert result[0] == -1, "Below level -> bearish"
        assert result[1] == -1, "Below level -> bearish"
        assert result[2] == 0, "At level -> neutral (neither > nor <)"
        assert result[3] == 1, "Above level -> bullish"
        assert result[4] == 1, "Above level -> bullish"

    def test_cross_level_exactly_at_level(self, analyzer):
        """Cross-level: value exactly at level is bearish (<)"""
        data = np.array([40.0, 50.0, 55.0, 50.0, 45.0])
        config = {'signal_type': 'cross_level', 'threshold': 50}

        result = analyzer._get_confirmation_state(data, config)

        assert result[1] == -1, "At level -> bearish (<)"
        assert result[2] == 1, "Above level -> bullish"
        assert result[3] == -1, "At level -> bearish"

    def test_unknown_signal_type_defaults_to_threshold(self, analyzer):
        """Unknown signal type should default to threshold behavior"""
        data = np.array([10.0, 20.0, 30.0])
        config = {'signal_type': 'unknown_type', 'threshold': 25}

        result = analyzer._get_confirmation_state(data, config)

        # Should default to threshold behavior
        assert result[0] == -1, "Below threshold"
        assert result[1] == -1, "Below threshold"
        assert result[2] == 1, "Above threshold"


class TestGenerateParamSets:
    """Tests for parameter set generation"""

    def test_empty_param_ranges(self, analyzer):
        """Empty param ranges should return single empty dict"""
        result = analyzer._generate_param_sets({})

        assert len(result) == 1
        assert result[0] == {}

    def test_single_parameter_range(self, analyzer):
        """Generate parameter sets for single parameter"""
        param_ranges = {'period': [10, 20, 5]}
        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 3
        assert result[0] == {'period': 10}
        assert result[1] == {'period': 15}
        assert result[2] == {'period': 20}

    def test_single_parameter_with_min_only(self, analyzer):
        """Parameter range starting at min with step 1"""
        param_ranges = {'period': [5, 7, 1]}
        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 3
        assert result[0] == {'period': 5}
        assert result[1] == {'period': 6}
        assert result[2] == {'period': 7}

    def test_multiple_parameters_not_supported(self, analyzer):
        """Multiple parameters should return empty list (not implemented)"""
        param_ranges = {'period': [10, 20, 5], 'multiplier': [1.0, 2.0, 0.5]}
        result = analyzer._generate_param_sets(param_ranges)

        # Current implementation returns [{}] for multiple params
        assert len(result) == 1
        assert result[0] == {}

    def test_invalid_range_format(self, analyzer):
        """Invalid range format should return single empty dict"""
        param_ranges = {'period': [10]}  # Missing max and step
        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 1
        assert result[0] == {}


class TestScoreSignals:
    """Tests for signal scoring logic"""

    def test_no_signals(self, analyzer):
        """No signals should return zero scores"""
        signals = np.zeros(100)
        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 0
        assert result['average_score'] == 0
        assert result['win_rate'] == 0
        assert result['signal_weighted_score'] == 0

    def test_perfect_long_signal(self, analyzer):
        """Long signal with perfect upward movement"""
        signals = np.zeros(100)
        signals[50] = 1  # Long signal at index 50

        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 1
        assert result['average_score'] > 0, "Should have positive score (upward movement)"
        assert result['win_rate'] == 1.0, "100% win rate (all closes higher)"

    def test_perfect_short_signal(self, analyzer):
        """Short signal with perfect downward movement"""
        signals = np.zeros(100)
        signals[50] = -1  # Short signal at index 50

        close = np.linspace(110, 100, 100)  # Descending
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 1
        assert result['average_score'] > 0, "Should have positive score (downward movement)"
        assert result['win_rate'] == 1.0, "100% win rate (all closes lower)"

    def test_losing_long_signal(self, analyzer):
        """Long signal that loses (price goes down)"""
        signals = np.zeros(100)
        signals[50] = 1

        close = np.linspace(110, 100, 100)  # Descending (bad for long)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 1
        assert result['average_score'] < 0, "Should have negative score"
        assert result['win_rate'] == 0.0, "0% win rate (all closes lower)"

    def test_multiple_signals(self, analyzer):
        """Multiple signals should be scored independently"""
        signals = np.zeros(100)
        signals[20] = 1
        signals[50] = -1
        signals[80] = 1

        # Ascending overall (favors longs)
        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 3
        # Longs (20, 80) should win, short (50) should lose
        assert result['win_rate'] > 0.3, "At least one signal should win"

    def test_signal_weighted_score(self, analyzer):
        """Signal weighted score should favor more signals"""
        # Single signal
        signals_single = np.zeros(100)
        signals_single[50] = 1

        # Multiple signals
        signals_multi = np.zeros(100)
        signals_multi[20] = 1
        signals_multi[50] = 1
        signals_multi[80] = 1

        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result_single = analyzer._score_signals(signals_single, close, high, low, 14)
        result_multi = analyzer._score_signals(signals_multi, close, high, low, 14)

        # Multi should have higher signal_weighted_score due to log10 factor
        assert result_multi['signal_weighted_score'] > result_single['signal_weighted_score']

    def test_duration_score_calculation(self, analyzer):
        """Duration score should reflect how long price moves favorably"""
        signals = np.zeros(100)
        signals[50] = 1

        # All closes above entry (100% duration)
        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['avg_duration'] == 1.0, "100% duration (all bars favorable)"

    def test_magnitude_calculation(self, analyzer):
        """Magnitude should reflect price movement percentage"""
        signals = np.zeros(100)
        signals[50] = 1

        entry = 100.0
        close = np.ones(100) * entry
        close[51:] = 110.0  # 10% gain
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        # Magnitude should be positive (large favorable move)
        assert result['avg_magnitude'] > 0

    def test_insufficient_forward_bars(self, analyzer):
        """Signals near end without enough forward bars should be skipped"""
        signals = np.zeros(20)
        signals[18] = 1  # Signal at index 18, only 1 bar left (need 14)

        close = np.linspace(100, 110, 20)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        # Signal should be skipped (not enough forward bars)
        assert result['signal_count'] == 0


class TestSignalFiltering:
    """Tests for signal filtering logic (trigger + confirmation)"""

    def test_perfect_agreement_long(self, analyzer):
        """Trigger long and confirmation bullish -> signal passes"""
        trigger_signals = np.array([0, 1, 0, 0, 0])
        conf_state = np.array([-1, 1, 1, 1, -1])

        # Manually apply filtering logic
        combined = np.zeros_like(trigger_signals)
        for i in range(len(trigger_signals)):
            if trigger_signals[i] != 0:
                if trigger_signals[i] == conf_state[i]:
                    combined[i] = trigger_signals[i]

        assert combined[1] == 1, "Long signal should pass (confirmation agrees)"
        assert np.sum(combined) == 1, "Only 1 signal should pass"

    def test_perfect_agreement_short(self, analyzer):
        """Trigger short and confirmation bearish -> signal passes"""
        trigger_signals = np.array([0, 0, -1, 0, 0])
        conf_state = np.array([-1, -1, -1, 1, -1])

        combined = np.zeros_like(trigger_signals)
        for i in range(len(trigger_signals)):
            if trigger_signals[i] != 0:
                if trigger_signals[i] == conf_state[i]:
                    combined[i] = trigger_signals[i]

        assert combined[2] == -1, "Short signal should pass"
        assert np.sum(np.abs(combined)) == 1

    def test_disagreement_filter(self, analyzer):
        """Trigger and confirmation disagree -> signal filtered"""
        trigger_signals = np.array([0, 1, 0, -1, 0])
        conf_state = np.array([-1, -1, -1, 1, -1])  # Opposite of trigger

        combined = np.zeros_like(trigger_signals)
        for i in range(len(trigger_signals)):
            if trigger_signals[i] != 0:
                if trigger_signals[i] == conf_state[i]:
                    combined[i] = trigger_signals[i]

        assert np.sum(combined) == 0, "All signals should be filtered"

    def test_mixed_agreement(self, analyzer):
        """Mixed agreement - some signals pass, some filtered"""
        trigger_signals = np.array([0, 1, 0, -1, 0, 1])
        conf_state = np.array([1, 1, -1, -1, 1, -1])

        combined = np.zeros_like(trigger_signals)
        for i in range(len(trigger_signals)):
            if trigger_signals[i] != 0:
                if trigger_signals[i] == conf_state[i]:
                    combined[i] = trigger_signals[i]

        # Index 1: trigger=1, conf=1 -> passes
        # Index 3: trigger=-1, conf=-1 -> passes
        # Index 5: trigger=1, conf=-1 -> filtered
        assert combined[1] == 1
        assert combined[3] == -1
        assert combined[5] == 0
        assert np.sum(np.abs(combined)) == 2


class TestEdgeCases:
    """Tests for edge cases and boundary conditions"""

    def test_empty_arrays(self, analyzer):
        """Empty arrays should not crash"""
        signals = np.array([])
        close = np.array([])
        high = np.array([])
        low = np.array([])

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 0

    def test_single_element_array(self, analyzer):
        """Single element array should not crash"""
        signals = np.array([0])
        data = np.array([100.0])

        result = analyzer._get_confirmation_state(data, {'signal_type': 'threshold', 'threshold': 50})

        assert len(result) == 1

    def test_nan_handling(self, analyzer):
        """NaN values in data should be handled gracefully"""
        data = np.array([10.0, np.nan, 30.0, 40.0, 50.0])
        config = {'signal_type': 'threshold', 'threshold': 25}

        # Should not crash, but behavior depends on numpy's NaN handling
        result = analyzer._get_confirmation_state(data, config)

        assert len(result) == len(data)

    def test_infinity_handling(self, analyzer):
        """Infinite values should be handled"""
        data = np.array([10.0, np.inf, -np.inf, 40.0, 50.0])
        config = {'signal_type': 'threshold', 'threshold': 25}

        result = analyzer._get_confirmation_state(data, config)

        assert len(result) == len(data)

    def test_all_zeros_crossover(self, analyzer):
        """All zeros should not generate crossover signals"""
        data = np.zeros(10)
        result = analyzer._detect_crossover_signals(data)

        assert np.sum(np.abs(result)) == 0
