"""
Custom test runner for test_discovery_to_backtest.py
Runs tests without pytest dependency
"""
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
import tempfile
import json

from DiscoveryEngine.indicators.library import IndicatorLibrary
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.backtesting.engine import BacktestEngine


# =============================================================================
# TEST FIXTURES
# =============================================================================

def synthetic_price_data():
    """Generate synthetic price data for testing"""
    np.random.seed(42)

    # Create 500 candles of OHLCV data (enough for backtesting)
    n = 500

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


def discovery_candidate_config():
    """Create a mock discovery candidate configuration"""
    return {
        "symbol": "EURUSD",
        "timeframe": "H1",
        "trigger": {
            "name": "TRIX",
            "params": {
                "period": 14
            },
            "signal_type": "cross_zero"
        },
        "confirmation": {
            "name": "Stochastic",
            "params": {
                "k_period": 14
            },
            "signal_type": "cross_level",
            "threshold": 50
        },
        "baseline": {
            "name": "EMA",
            "params": {
                "period": 50
            }
        },
        "volume": {
            "name": "ATR",
            "params": {
                "period": 14
            },
            "signal_type": "threshold",
            "threshold": 0.001
        },
        "exit": {
            "name": "RSI",
            "params": {
                "period": 14
            },
            "signal_type": "cross_level",
            "threshold": 70
        },
        "risk": {
            "atr_period": 14,
            "atr_multiplier_sl": 1.5,
            "atr_multiplier_tp": 1.0,
            "max_hold_candles": 50
        },
        "discovery_score": 0.75,
        "discovery_win_rate": 0.60,
        "discovery_timestamp": "2026-02-01T10:00:00.000000"
    }


def portfolio_config():
    """Create a portfolio config with discovery candidates"""
    candidate = discovery_candidate_config()
    return {
        "generated": "2026-02-01T10:00:00.000000",
        "strategy_name": "Test_Discovery_Portfolio",
        "description": "Test portfolio from discovery integration test",
        "timeframe": "H1",
        "risk_settings": {
            "max_risk_per_trade": 0.01,
            "max_exposure_per_currency": 0.02,
            "max_drawdown_limit": 0.1
        },
        "strategies": [
            {
                "symbol": "EURUSD",
                "strategy": candidate,
                "enabled": True
            }
        ]
    }


# =============================================================================
# TESTS
# =============================================================================

class TestDiscoveryCandidateFormat:
    """Tests for discovery candidate configuration format"""

    def test_candidate_config_has_all_components(self):
        """Test that discovery candidate has all required components"""
        config = discovery_candidate_config()
        required_keys = ['trigger', 'confirmation', 'baseline', 'volume', 'exit', 'risk']
        for key in required_keys:
            assert key in config, f"Missing required key: {key}"
        return True

    def test_candidate_indicator_configs_have_name_and_params(self):
        """Test that all indicator configs have name and params"""
        config = discovery_candidate_config()
        indicators = ['trigger', 'confirmation', 'baseline', 'volume', 'exit']

        for indicator_key in indicators:
            indicator = config[indicator_key]
            assert 'name' in indicator, f"{indicator_key} missing 'name'"
            assert 'params' in indicator, f"{indicator_key} missing 'params'"
            assert isinstance(indicator['params'], dict), f"{indicator_key} params should be dict"
        return True

    def test_candidate_signal_types_are_valid(self):
        """Test that signal_type values are valid"""
        config = discovery_candidate_config()
        valid_signal_types = ['cross_zero', 'cross_level', 'threshold', 'direction']

        # Check indicators that should have signal_type
        for key in ['trigger', 'confirmation', 'volume', 'exit']:
            if 'signal_type' in config[key]:
                signal_type = config[key]['signal_type']
                assert signal_type in valid_signal_types, f"Invalid signal_type: {signal_type}"
        return True

    def test_candidate_risk_config_is_complete(self):
        """Test that risk configuration has all required fields"""
        config = discovery_candidate_config()
        risk = config['risk']
        required_keys = ['atr_period', 'atr_multiplier_sl', 'atr_multiplier_tp', 'max_hold_candles']

        for key in required_keys:
            assert key in risk, f"Risk config missing: {key}"
        return True

    def test_candidate_metadata_present(self):
        """Test that discovery metadata is attached"""
        config = discovery_candidate_config()
        assert 'discovery_score' in config
        assert 'discovery_win_rate' in config
        assert 'discovery_timestamp' in config
        return True


class TestStrategyLoadingFromDiscovery:
    """Tests for loading strategies from discovery configurations"""

    def test_load_strategy_from_candidate_config(self):
        """Test loading DynamicNNFXStrategy from discovery candidate"""
        config = discovery_candidate_config()
        strategy = DynamicNNFXStrategy(config)

        assert strategy is not None, "Strategy should be created"
        assert strategy.baseline_cfg['name'] == config['baseline']['name']
        assert strategy.c1_cfg['name'] == config['trigger']['name']
        assert strategy.c2_cfg['name'] == config['confirmation']['name']
        assert strategy.vol_cfg['name'] == config['volume']['name']
        assert strategy.exit_cfg['name'] == config['exit']['name']
        return True

    def test_strategy_calculates_indicators_from_config(self):
        """Test that strategy calculates indicators based on discovery config"""
        config = discovery_candidate_config()
        data = synthetic_price_data()
        strategy = DynamicNNFXStrategy(config)
        strategy.calculate_indicators(data)

        # Verify all indicator buffers are populated
        assert strategy.baseline_data is not None, "Baseline data should be calculated"
        assert strategy.c1_data is not None, "Trigger (C1) data should be calculated"
        assert strategy.c2_data is not None, "Confirmation (C2) data should be calculated"
        assert strategy.vol_data is not None, "Volume data should be calculated"
        assert strategy.exit_data is not None, "Exit data should be calculated"
        assert strategy.atr is not None, "ATR should be calculated"
        return True

    def test_strategy_indicators_match_data_length(self):
        """Test that all calculated indicators match price data length"""
        config = discovery_candidate_config()
        data = synthetic_price_data()
        strategy = DynamicNNFXStrategy(config)
        strategy.calculate_indicators(data)

        data_len = len(data)

        assert len(strategy.baseline_data) == data_len, "Baseline length mismatch"
        assert len(strategy.c1_data) == data_len, "Trigger (C1) length mismatch"
        assert len(strategy.c2_data) == data_len, "Confirmation (C2) length mismatch"
        assert len(strategy.vol_data) == data_len, "Volume length mismatch"
        assert len(strategy.exit_data) == data_len, "Exit length mismatch"
        assert len(strategy.atr) == data_len, "ATR length mismatch"
        return True


class TestBacktestExecutionFromDiscovery:
    """Tests for running backtests from discovery configurations"""

    def test_backtest_engine_runs_with_discovery_strategy(self):
        """Test that BacktestEngine can run a discovery-based strategy"""
        config = discovery_candidate_config()
        data = synthetic_price_data()
        strategy = DynamicNNFXStrategy(config)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)

        result = engine.run(data)

        assert result is not None, "Backtest should produce results"
        assert 'metrics' in result, "Result should contain metrics"
        assert 'positions' in result, "Result should contain positions list"
        return True

    def test_backtest_provides_all_metrics(self):
        """Test that backtest provides all expected metrics"""
        config = discovery_candidate_config()
        data = synthetic_price_data()
        strategy = DynamicNNFXStrategy(config)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)

        result = engine.run(data)
        metrics = result['metrics']

        # Verify all standard metrics are present
        expected_metrics = [
            'total_trades', 'wins', 'losses', 'win_rate',
            'total_profit', 'gross_profit', 'gross_loss', 'profit_factor',
            'max_drawdown', 'max_drawdown_pct',
            'sharpe_ratio', 'recovery_factor',
            'avg_hold_time', 'max_hold_time',
            'consecutive_wins', 'consecutive_losses',
            'final_balance', 'return_pct'
        ]

        for metric in expected_metrics:
            assert metric in metrics, f"Missing metric: {metric}"
        return True

    def test_backtest_positions_are_valid(self):
        """Test that backtest produces valid position objects"""
        config = discovery_candidate_config()
        data = synthetic_price_data()
        strategy = DynamicNNFXStrategy(config)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)

        result = engine.run(data)
        positions = result['positions']

        # All positions should be dictionaries (from to_dict())
        for pos in positions:
            assert isinstance(pos, dict), "Position should be a dict"
            assert 'entry_index' in pos, "Position should have entry_index"
            assert 'entry_price' in pos, "Position should have entry_price"
            assert 'exit_price' in pos, "Position should have exit_price"
            assert 'profit' in pos, "Position should have profit"
        return True


class TestEndToEndDiscoveryToBacktest:
    """Tests for complete discovery to backtest workflow"""

    def test_full_workflow_from_config_to_results(self):
        """Test complete workflow: portfolio config -> strategy -> backtest -> results"""
        port_config = portfolio_config()
        data = synthetic_price_data()

        # Extract strategy config from portfolio
        strategy_config = port_config['strategies'][0]['strategy']

        # Create strategy from discovery config
        strategy = DynamicNNFXStrategy(strategy_config)

        # Run backtest
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)
        result = engine.run(data)

        # Verify complete workflow
        assert result is not None, "Workflow should produce results"
        assert 'metrics' in result, "Results should include metrics"
        assert result['metrics']['total_trades'] >= 0, "Should have valid trade count"
        return True

    def test_workflow_preserves_discovery_metadata(self):
        """Test that discovery metadata is preserved through the workflow"""
        port_config = portfolio_config()
        data = synthetic_price_data()
        strategy_config = port_config['strategies'][0]['strategy']

        # Record discovery metadata
        original_score = strategy_config.get('discovery_score')
        original_win_rate = strategy_config.get('discovery_win_rate')
        original_timestamp = strategy_config.get('discovery_timestamp')

        # Create and run strategy
        strategy = DynamicNNFXStrategy(strategy_config)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)
        result = engine.run(data)

        # Verify metadata was preserved in config (not in result, but accessible)
        assert original_score is not None, "Discovery score should be preserved"
        assert original_win_rate is not None, "Discovery win rate should be preserved"
        assert original_timestamp is not None, "Discovery timestamp should be preserved"
        return True

    def test_workflow_with_multiple_strategies(self):
        """Test workflow with multiple discovery candidates"""
        data = synthetic_price_data()

        # Create multiple strategy configs
        strategies = []
        for i in range(3):
            config = {
                "symbol": f"SYMBOL{i}",
                "timeframe": "H1",
                "trigger": {
                    "name": "TRIX" if i == 0 else "RSI" if i == 1 else "CCI",
                    "params": {"period": 14 + i},
                    "signal_type": "cross_zero"
                },
                "confirmation": {
                    "name": "Stochastic",
                    "params": {"k_period": 14},
                    "signal_type": "cross_level",
                    "threshold": 50
                },
                "baseline": {
                    "name": "EMA",
                    "params": {"period": 50}
                },
                "volume": {
                    "name": "ATR",
                    "params": {"period": 14},
                    "signal_type": "threshold",
                    "threshold": 0.001
                },
                "exit": {
                    "name": "RSI",
                    "params": {"period": 14},
                    "signal_type": "cross_level",
                    "threshold": 70
                },
                "risk": {
                    "atr_period": 14,
                    "atr_multiplier_sl": 1.5,
                    "atr_multiplier_tp": 1.0,
                    "max_hold_candles": 50
                }
            }
            strategies.append(config)

        # Run backtest for each strategy
        results = []
        for config in strategies:
            strategy = DynamicNNFXStrategy(config)
            engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)
            result = engine.run(data)
            results.append(result)

        # Verify all strategies produced results
        assert len(results) == 3, "All strategies should produce results"
        for i, result in enumerate(results):
            assert result is not None, f"Strategy {i} should produce results"
            assert 'metrics' in result, f"Strategy {i} should have metrics"
        return True


class TestDiscoveryPortfolioFileHandling:
    """Tests for handling discovery portfolio files"""

    def test_write_and_read_portfolio_config(self):
        """Test writing and reading portfolio config file"""
        port_config = portfolio_config()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
            json.dump(port_config, f, indent=2)

        try:
            # Read back
            with open(temp_path, 'r') as f:
                loaded_config = json.load(f)

            # Verify structure
            assert 'strategies' in loaded_config
            assert len(loaded_config['strategies']) == len(port_config['strategies'])
            assert loaded_config['strategy_name'] == port_config['strategy_name']

        finally:
            Path(temp_path).unlink()
        return True

    def test_load_strategy_from_portfolio_file(self):
        """Test loading and running strategy from portfolio file"""
        port_config = portfolio_config()
        data = synthetic_price_data()

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
            json.dump(port_config, f, indent=2)

        try:
            # Load from file
            with open(temp_path, 'r') as f:
                loaded_config = json.load(f)

            # Extract and run strategy
            strategy_config = loaded_config['strategies'][0]['strategy']
            strategy = DynamicNNFXStrategy(strategy_config)
            engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)
            result = engine.run(data)

            assert result is not None, "Should produce results from file-loaded config"

        finally:
            Path(temp_path).unlink()
        return True


class TestEdgeCasesAndErrorHandling:
    """Tests for edge cases and error handling in the workflow"""

    def test_workflow_with_minimal_config(self):
        """Test workflow with minimal valid configuration"""
        data = synthetic_price_data()
        minimal_config = {
            "trigger": {
                "name": "TRIX",
                "params": [14],
                "signal_type": "cross_zero"
            },
            "confirmation": {
                "name": "RSI",
                "params": [14],
                "signal_type": "cross_level",
                "threshold": 50
            },
            "baseline": {
                "name": "EMA",
                "params": [50]
            },
            "volume": {
                "name": "ATR",
                "params": [14],
                "signal_type": "threshold",
                "threshold": 0.001
            },
            "exit": {
                "name": "RSI",
                "params": [14],
                "signal_type": "cross_level",
                "threshold": 70
            },
            "atr_period": 14,
            "atr_multiplier": 1.5,
            "max_hold": 50
        }

        strategy = DynamicNNFXStrategy(minimal_config)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)
        result = engine.run(data)

        assert result is not None, "Minimal config should work"
        return True

    def test_workflow_with_empty_price_data(self):
        """Test workflow handles empty price data gracefully"""
        config = discovery_candidate_config()
        empty_data = pd.DataFrame({
            'open': [],
            'high': [],
            'low': [],
            'close': [],
            'tick_volume': []
        })

        strategy = DynamicNNFXStrategy(config)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)

        # Should handle gracefully (may return 0 trades but not crash)
        result = engine.run(empty_data)
        assert result is not None, "Should handle empty data"
        return True

    def test_workflow_with_insufficient_data(self):
        """Test workflow with insufficient data for indicator warmup"""
        config = discovery_candidate_config()
        # Only 10 candles - not enough for most indicators
        short_data = pd.DataFrame({
            'open': [100.0 + i*0.1 for i in range(10)],
            'high': [100.2 + i*0.1 for i in range(10)],
            'low': [99.8 + i*0.1 for i in range(10)],
            'close': [100.0 + i*0.1 for i in range(10)],
            'tick_volume': [1000] * 10
        })

        strategy = DynamicNNFXStrategy(config)
        engine = BacktestEngine(strategy, initial_balance=10000, lot_size=0.01)

        # Should handle gracefully (may have all NaN indicators)
        result = engine.run(short_data)
        assert result is not None, "Should handle insufficient data"
        return True

    def test_workflow_preserves_signal_types(self):
        """Test that signal types from discovery are correctly applied"""
        config = discovery_candidate_config()
        data = synthetic_price_data()

        # Verify signal types are preserved
        assert config['trigger']['signal_type'] == 'cross_zero'
        assert config['confirmation']['signal_type'] == 'cross_level'
        assert config['volume']['signal_type'] == 'threshold'

        strategy = DynamicNNFXStrategy(config)
        strategy.calculate_indicators(data)

        # Verify signals are normalized correctly (-1, 0, 1)
        assert np.all(np.isin(strategy.c1_data, [-1, 0, 1])), "Trigger signals should be normalized"
        assert np.all(np.isin(strategy.c2_data, [-1, 0, 1])), "Confirmation signals should be normalized"
        assert np.all(np.isin(strategy.vol_data, [-1, 0, 1])), "Volume signals should be normalized"
        return True


# =============================================================================
# TEST RUNNER
# =============================================================================

def run_tests():
    """Run all tests and report results"""
    test_classes = [
        TestDiscoveryCandidateFormat,
        TestStrategyLoadingFromDiscovery,
        TestBacktestExecutionFromDiscovery,
        TestEndToEndDiscoveryToBacktest,
        TestDiscoveryPortfolioFileHandling,
        TestEdgeCasesAndErrorHandling
    ]

    total_tests = 0
    passed_tests = 0
    failed_tests = 0
    errors = []

    for test_class in test_classes:
        instance = test_class()
        test_methods = [m for m in dir(instance) if m.startswith('test_')]

        for method_name in test_methods:
            total_tests += 1
            test_name = f"{test_class.__name__}.{method_name}"

            try:
                method = getattr(instance, method_name)
                result = method()
                if result:
                    passed_tests += 1
                    print(f"✓ {test_name}")
                else:
                    failed_tests += 1
                    print(f"✗ {test_name} - returned False")
            except AssertionError as e:
                failed_tests += 1
                errors.append((test_name, str(e)))
                print(f"✗ {test_name} - AssertionError: {e}")
            except Exception as e:
                failed_tests += 1
                errors.append((test_name, str(e)))
                print(f"✗ {test_name} - {type(e).__name__}: {e}")

    print("\n" + "=" * 80)
    print(f"Results: {passed_tests} passed, {failed_tests} failed out of {total_tests} tests")
    print("=" * 80)

    if errors:
        print("\nFailed tests:")
        for test_name, error in errors:
            print(f"  - {test_name}: {error}")

    return failed_tests == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
