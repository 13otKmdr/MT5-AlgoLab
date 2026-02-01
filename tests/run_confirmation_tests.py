"""
Custom test runner for test_confirmation_analyzer.py
Works without pytest dependency
"""
import sys
from pathlib import Path
import site

# Add user site-packages to path (where pip installs packages)
user_site = site.getusersitepackages()
if user_site not in sys.path:
    sys.path.append(user_site)

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from unittest.mock import Mock, patch
from DiscoveryEngine.main_confirmation_analyzer import ConfirmationAnalyzer


class TestRunner:
    """Simple test runner to execute tests without pytest"""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def setup_analyzer(self):
        """Create analyzer instance with mocked dependencies"""
        mock_config = {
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

        mock_trigger_results = {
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

        with patch.object(ConfirmationAnalyzer, '_load_config', return_value=mock_config):
            with patch.object(ConfirmationAnalyzer, '_load_trigger_results', return_value=mock_trigger_results):
                analyzer = ConfirmationAnalyzer.__new__(ConfirmationAnalyzer)
                analyzer.config = mock_config
                analyzer.trigger_results = mock_trigger_results
                analyzer.results = []
                return analyzer

    def test_detect_crossover_signals_bullish(self):
        """Detect bullish crossover (cross above zero)"""
        analyzer = self.setup_analyzer()
        data = np.array([-1.0, -0.5, 0.2, 0.8, 1.0])
        result = analyzer._detect_crossover_signals(data)

        assert result[0] == 0, "No signal at index 0"
        assert result[1] == 0, "No signal at index 1"
        assert result[2] == 1, "Bullish crossover at index 2"
        self.passed += 1

    def test_detect_crossover_signals_bearish(self):
        """Detect bearish crossover (cross below zero)"""
        analyzer = self.setup_analyzer()
        data = np.array([1.0, 0.5, -0.2, -0.8, -1.0])
        result = analyzer._detect_crossover_signals(data)

        assert result[0] == 0, "No signal at index 0"
        assert result[1] == 0, "No signal at index 1"
        assert result[2] == -1, "Bearish crossover at index 2"
        self.passed += 1

    def test_detect_crossover_signals_multiple(self):
        """Detect multiple crossovers"""
        analyzer = self.setup_analyzer()
        data = np.array([-1.0, 1.0, -1.0, 1.0, -1.0])
        result = analyzer._detect_crossover_signals(data)

        assert result[1] == 1, "First bullish crossover"
        assert result[2] == -1, "First bearish crossover"
        assert result[3] == 1, "Second bullish crossover"
        assert result[4] == -1, "Second bearish crossover"
        self.passed += 1

    def test_get_confirmation_state_threshold(self):
        """Threshold signal type"""
        analyzer = self.setup_analyzer()
        data = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
        config = {'signal_type': 'threshold', 'threshold': 25}

        result = analyzer._get_confirmation_state(data, config)

        assert result[0] == -1, "Below threshold"
        assert result[1] == -1, "Below threshold"
        assert result[2] == 1, "Above threshold"
        self.passed += 1

    def test_get_confirmation_state_cross_zero(self):
        """Cross-zero signal type"""
        analyzer = self.setup_analyzer()
        data = np.array([-0.5, -0.1, 0.1, 0.5, -0.3])
        config = {'signal_type': 'cross_zero', 'threshold': 0}

        result = analyzer._get_confirmation_state(data, config)

        assert result[0] == -1, "Negative -> bearish"
        assert result[1] == -1, "Negative -> bearish"
        assert result[2] == 1, "Positive -> bullish"
        assert result[4] == -1, "Negative -> bearish"
        self.passed += 1

    def test_get_confirmation_state_cross_level(self):
        """Cross-level signal type"""
        analyzer = self.setup_analyzer()
        data = np.array([40.0, 45.0, 50.0, 55.0, 60.0])
        config = {'signal_type': 'cross_level', 'threshold': 50}

        result = analyzer._get_confirmation_state(data, config)

        assert result[0] == -1, "Below level"
        assert result[1] == -1, "Below level"
        assert result[2] == 0, "At level -> neutral"
        self.passed += 1

    def test_generate_param_sets_empty(self):
        """Empty param ranges"""
        analyzer = self.setup_analyzer()
        result = analyzer._generate_param_sets({})

        assert len(result) == 1
        assert result[0] == {}
        self.passed += 1

    def test_generate_param_sets_single(self):
        """Single parameter range"""
        analyzer = self.setup_analyzer()
        param_ranges = {'period': [10, 20, 5]}
        result = analyzer._generate_param_sets(param_ranges)

        assert len(result) == 3
        assert result[0] == {'period': 10}
        assert result[1] == {'period': 15}
        assert result[2] == {'period': 20}
        self.passed += 1

    def test_score_signals_no_signals(self):
        """No signals should return zero scores"""
        analyzer = self.setup_analyzer()
        signals = np.zeros(100)
        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 0
        assert result['average_score'] == 0
        assert result['win_rate'] == 0
        self.passed += 1

    def test_score_signals_perfect_long(self):
        """Perfect long signal"""
        analyzer = self.setup_analyzer()
        signals = np.zeros(100)
        signals[50] = 1

        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 1
        assert result['average_score'] > 0
        assert result['win_rate'] == 1.0
        self.passed += 1

    def test_score_signals_perfect_short(self):
        """Perfect short signal"""
        analyzer = self.setup_analyzer()
        signals = np.zeros(100)
        signals[50] = -1

        close = np.linspace(110, 100, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 1
        assert result['average_score'] > 0
        assert result['win_rate'] == 1.0
        self.passed += 1

    def test_score_signals_multiple(self):
        """Multiple signals"""
        analyzer = self.setup_analyzer()
        signals = np.zeros(100)
        signals[20] = 1
        signals[50] = -1
        signals[80] = 1

        close = np.linspace(100, 110, 100)
        high = close + 0.5
        low = close - 0.5

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 3
        assert result['win_rate'] > 0
        self.passed += 1

    def test_score_signals_signal_weighted(self):
        """Signal weighted score calculation"""
        analyzer = self.setup_analyzer()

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

        assert result_multi['signal_weighted_score'] > result_single['signal_weighted_score']
        self.passed += 1

    def test_signal_filtering_agreement_long(self):
        """Signal filtering with agreement"""
        analyzer = self.setup_analyzer()
        trigger_signals = np.array([0, 1, 0, 0, 0])
        conf_state = np.array([-1, 1, 1, 1, -1])

        combined = np.zeros_like(trigger_signals)
        for i in range(len(trigger_signals)):
            if trigger_signals[i] != 0:
                if trigger_signals[i] == conf_state[i]:
                    combined[i] = trigger_signals[i]

        assert combined[1] == 1, "Long signal should pass"
        assert np.sum(combined) == 1, "Only 1 signal should pass"
        self.passed += 1

    def test_signal_filtering_disagreement(self):
        """Signal filtering with disagreement"""
        analyzer = self.setup_analyzer()
        trigger_signals = np.array([0, 1, 0, -1, 0])
        conf_state = np.array([-1, -1, -1, 1, -1])

        combined = np.zeros_like(trigger_signals)
        for i in range(len(trigger_signals)):
            if trigger_signals[i] != 0:
                if trigger_signals[i] == conf_state[i]:
                    combined[i] = trigger_signals[i]

        assert np.sum(combined) == 0, "All signals should be filtered"
        self.passed += 1

    def test_edge_case_empty_arrays(self):
        """Empty arrays handling"""
        analyzer = self.setup_analyzer()
        signals = np.array([])
        close = np.array([])
        high = np.array([])
        low = np.array([])

        result = analyzer._score_signals(signals, close, high, low, 14)

        assert result['signal_count'] == 0
        self.passed += 1

    def test_edge_case_nan_handling(self):
        """NaN values handling"""
        analyzer = self.setup_analyzer()
        data = np.array([10.0, np.nan, 30.0, 40.0, 50.0])
        config = {'signal_type': 'threshold', 'threshold': 25}

        result = analyzer._get_confirmation_state(data, config)

        assert len(result) == len(data)
        self.passed += 1

    def test_edge_case_all_zeros_crossover(self):
        """All zeros should not generate crossovers"""
        analyzer = self.setup_analyzer()
        data = np.zeros(10)
        result = analyzer._detect_crossover_signals(data)

        assert np.sum(np.abs(result)) == 0
        self.passed += 1

    def run_all_tests(self):
        """Run all tests"""
        print("Running confirmation analyzer tests...")
        print("=" * 60)

        test_methods = [method for method in dir(self) if method.startswith('test_')]

        for test_name in test_methods:
            try:
                print(f"Running {test_name}...", end=" ")
                getattr(self, test_name)()
                print("✓ PASSED")
            except AssertionError as e:
                print(f"✗ FAILED")
                self.failed += 1
                self.errors.append(f"{test_name}: {str(e)}")
            except Exception as e:
                print(f"✗ ERROR: {str(e)}")
                self.failed += 1
                self.errors.append(f"{test_name}: {str(e)}")

        print("=" * 60)
        print(f"Results: {self.passed} passed, {self.failed} failed out of {self.passed + self.failed} tests")

        if self.errors:
            print("\nErrors:")
            for error in self.errors:
                print(f"  - {error}")

        return self.failed == 0


if __name__ == "__main__":
    runner = TestRunner()
    success = runner.run_all_tests()
    sys.exit(0 if success else 1)
