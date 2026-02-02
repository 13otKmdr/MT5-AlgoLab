"""
Integration tests for spread in backtesting flow

Tests the complete spread functionality including:
- SpreadCalculator configuration and calculation
- Spread adjustment on entry and exit
- Spread tracking through Position class
- Integration with BacktestEngine
- Spread cost breakdown in metrics
"""

import sys
import os
import site

# Ensure user site-packages is in path for pandas/numpy
user_site = site.getusersitepackages()
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Add parent directory to path for StrategyFactory imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest
import pandas as pd
import numpy as np
from datetime import datetime, time
from unittest.mock import Mock, patch

from StrategyFactory.backtesting.spread_calculator import SpreadCalculator
from StrategyFactory.backtesting.spread_loader import SpreadConfigLoader
from StrategyFactory.backtesting.position import Position
from StrategyFactory.backtesting.metrics import PerformanceMetrics
from StrategyFactory.backtesting.engine import BacktestEngine


class TestSpreadCalculator(unittest.TestCase):
    """Test SpreadCalculator basic functionality"""

    def setUp(self):
        """Create a simple spread calculator for testing"""
        self.simple_config = {
            'news_multiplier': 2.0,
            'max_spread_multiplier': 5.0
        }
        self.calculator = SpreadCalculator(config_path=self.simple_config)

    def test_calculator_initialization(self):
        """Test calculator initializes with simple config"""
        self.assertIsNotNone(self.calculator)
        self.assertEqual(self.calculator._simple_config, self.simple_config)

    def test_get_base_spread(self):
        """Test base spread calculation"""
        spread = self.calculator.get_spread("EURUSD", datetime(2024, 1, 15, 10, 0))
        self.assertEqual(spread, 1.0)  # Simple config uses 1.0 as base

    def test_get_spread_with_news(self):
        """Test spread with news multiplier"""
        spread = self.calculator.get_spread(
            "EURUSD",
            datetime(2024, 1, 15, 10, 0),
            has_news=True
        )
        self.assertEqual(spread, 2.0)  # Base 1.0 * News 2.0

    def test_get_spread_with_news_impact(self):
        """Test spread with explicit news impact"""
        spread = self.calculator.get_spread(
            "EURUSD",
            datetime(2024, 1, 15, 10, 0),
            has_news=True,
            news_impact='high_impact'
        )
        self.assertEqual(spread, 2.0)  # Base 1.0 * News 2.0

    def test_max_spread_cap(self):
        """Test that spread multiplier caps at maximum"""
        # With simple config, max is 5.0
        # If we try to apply 10x multiplier, it should cap at 5x
        spread = self.calculator.get_spread_with_multipliers(
            "EURUSD",
            datetime(2024, 1, 15, 10, 0),
            session_multiplier=3.0,
            news_multiplier=5.0  # Would be 15x total, but capped at 5x
        )
        self.assertEqual(spread, 5.0)  # Base 1.0 * Max 5.0

    def test_adjust_entry_price_long(self):
        """Test entry price adjustment for long position"""
        adjusted_price, spread_cost = self.calculator.adjust_entry_price(
            "EURUSD",
            1.1000,
            datetime(2024, 1, 15, 10, 0),
            direction='long'
        )
        self.assertEqual(adjusted_price, 1.1000 + 1.0)  # Buy at ask
        self.assertEqual(spread_cost, 1.0)

    def test_adjust_entry_price_short(self):
        """Test entry price adjustment for short position"""
        adjusted_price, spread_cost = self.calculator.adjust_entry_price(
            "EURUSD",
            1.1000,
            datetime(2024, 1, 15, 10, 0),
            direction='short'
        )
        self.assertEqual(adjusted_price, 1.1000 - 1.0)  # Sell at bid
        self.assertEqual(spread_cost, 1.0)

    def test_adjust_exit_price_long(self):
        """Test exit price adjustment for long position"""
        adjusted_price, spread_cost = self.calculator.adjust_exit_price(
            "EURUSD",
            1.1100,
            datetime(2024, 1, 15, 10, 0),
            direction='long'
        )
        self.assertEqual(adjusted_price, 1.1100 - 1.0)  # Sell at bid
        self.assertEqual(spread_cost, 1.0)

    def test_adjust_exit_price_short(self):
        """Test exit price adjustment for short position"""
        adjusted_price, spread_cost = self.calculator.adjust_exit_price(
            "EURUSD",
            1.0900,
            datetime(2024, 1, 15, 10, 0),
            direction='short'
        )
        self.assertEqual(adjusted_price, 1.0900 + 1.0)  # Buy at ask to cover
        self.assertEqual(spread_cost, 1.0)

    def test_get_spread_breakdown(self):
        """Test detailed spread breakdown"""
        breakdown = self.calculator.get_spread_breakdown(
            "EURUSD",
            datetime(2024, 1, 15, 10, 0),
            has_news=True
        )

        self.assertIn('base_spread', breakdown)
        self.assertIn('session', breakdown)
        self.assertIn('session_multiplier', breakdown)
        self.assertIn('has_news', breakdown)
        self.assertIn('news_multiplier', breakdown)
        self.assertIn('total_multiplier', breakdown)
        self.assertIn('final_spread', breakdown)

        self.assertEqual(breakdown['base_spread'], 1.0)
        self.assertEqual(breakdown['has_news'], True)
        self.assertEqual(breakdown['news_multiplier'], 2.0)
        self.assertEqual(breakdown['final_spread'], 2.0)


class TestSpreadInPosition(unittest.TestCase):
    """Test spread tracking through Position class"""

    def setUp(self):
        """Create a position with spread"""
        self.position = Position(
            entry_index=10,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01,
            entry_spread=0.0001  # 1 pip spread cost at entry
        )

    def test_position_entry_spread(self):
        """Test that entry spread is tracked"""
        self.assertEqual(self.position.entry_spread, 0.0001)
        self.assertEqual(self.position.total_spread_cost, 0.0001)

    def test_partial_close_with_spread(self):
        """Test partial close includes exit spread"""
        self.position.close_partial(
            exit_index=15,
            exit_price=1.1050,
            percent=0.5,
            exit_spread=0.00015  # 1.5 pips spread at TP1
        )

        self.assertEqual(self.position.tp1_exit_spread, 0.00015)
        # Total spread = entry (0.0001) + TP1 partial (0.00015 * 0.5)
        expected_spread = 0.0001 + (0.00015 * 0.5)
        self.assertAlmostEqual(self.position.total_spread_cost, expected_spread, places=6)

    def test_full_close_with_spread(self):
        """Test full close includes exit spread"""
        self.position.close(
            exit_index=20,
            exit_price=1.1080,
            exit_reason="exit_indicator",
            exit_spread=0.00012  # 1.2 pips spread at exit
        )

        self.assertEqual(self.position.exit_spread, 0.00012)
        # Total spread = entry (0.0001) + full exit (0.00012)
        expected_spread = 0.0001 + 0.00012
        self.assertAlmostEqual(self.position.total_spread_cost, expected_spread, places=6)

    def test_partial_then_full_close_with_spread(self):
        """Test spread tracking with partial then full close"""
        # Partial close
        self.position.close_partial(
            exit_index=15,
            exit_price=1.1050,
            percent=0.5,
            exit_spread=0.00015
        )

        # Full close of remainder
        self.position.close(
            exit_index=25,
            exit_price=1.1080,
            exit_reason="exit_indicator",
            exit_spread=0.00012
        )

        # Total spread = entry + TP1 partial (50%) + remainder exit (50%)
        expected_spread = 0.0001 + (0.00015 * 0.5) + (0.00012 * 0.5)
        self.assertAlmostEqual(self.position.total_spread_cost, expected_spread, places=6)

    def test_position_to_dict_includes_spread(self):
        """Test that position serialization includes spread information"""
        self.position.close_partial(exit_index=15, exit_price=1.1050, percent=0.5, exit_spread=0.00015)
        self.position.close(exit_index=25, exit_price=1.1080, exit_reason="exit_indicator", exit_spread=0.00012)

        pos_dict = self.position.to_dict()

        self.assertIn('entry_spread', pos_dict)
        self.assertIn('tp1_exit_spread', pos_dict)
        self.assertIn('exit_spread', pos_dict)
        self.assertIn('total_spread_cost', pos_dict)

        self.assertEqual(pos_dict['entry_spread'], 0.0001)
        self.assertEqual(pos_dict['tp1_exit_spread'], 0.00015)
        self.assertEqual(pos_dict['exit_spread'], 0.00012)


class TestSpreadInBacktestEngine(unittest.TestCase):
    """Test spread integration in BacktestEngine"""

    def setUp(self):
        """Create mock strategy and sample data with spread config"""
        # Create mock strategy
        self.strategy = Mock()
        self.strategy.get_strategy_info.return_value = {
            'name': 'TestStrategy',
            'parameters': {}
        }

        # Create simple spread config
        self.spread_config = {
            'news_multiplier': 2.0,
            'max_spread_multiplier': 5.0
        }

        # Create sample price data with datetime index
        np.random.seed(42)
        n_bars = 100
        dates = pd.date_range(start='2024-01-15', periods=n_bars, freq='h')
        self.price_data = pd.DataFrame({
            'open': np.random.uniform(1.1000, 1.1100, n_bars),
            'high': np.random.uniform(1.1100, 1.1200, n_bars),
            'low': np.random.uniform(1.0900, 1.1000, n_bars),
            'close': np.random.uniform(1.1000, 1.1100, n_bars),
            'volume': np.random.randint(1000, 10000, n_bars)
        }, index=dates)

        # Setup strategy mock methods
        self.strategy.calculate_indicators = Mock()
        self.strategy.get_entry_signal = Mock(return_value=False)
        self.strategy.check_exit = Mock(return_value=(False, None, None))

        # Add atr array for the engine
        self.strategy.atr = np.full(n_bars, 0.0010)  # 10 pips ATR

    def test_engine_with_spread_config(self):
        """Test engine initialization with spread config"""
        engine = BacktestEngine(
            strategy=self.strategy,
            initial_balance=10000,
            lot_size=0.01,
            spread_config=self.spread_config,
            symbol='EURUSD'
        )

        self.assertIsNotNone(engine.spread_calculator)
        self.assertEqual(engine.symbol, 'EURUSD')

    def test_engine_without_spread_config(self):
        """Test engine initialization without spread config"""
        engine = BacktestEngine(
            strategy=self.strategy,
            initial_balance=10000,
            lot_size=0.01
        )

        self.assertIsNone(engine.spread_calculator)

    def test_entry_with_spread_adjustment(self):
        """Test that entry price is adjusted for spread"""
        # Entry signal at bar 10
        entry_triggered = [False]

        def entry_signal(i):
            if i == 10 and not entry_triggered[0]:
                entry_triggered[0] = True
                return True
            return False

        self.strategy.get_entry_signal = Mock(side_effect=entry_signal)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        # Exit at end of data
        self.strategy.check_exit = Mock(return_value=(False, None, None))

        engine = BacktestEngine(
            strategy=self.strategy,
            initial_balance=10000,
            lot_size=0.01,
            spread_config=self.spread_config,
            symbol='EURUSD'
        )
        result = engine.run(self.price_data)

        # Should have one position
        self.assertEqual(len(result['positions']), 1)
        position = result['positions'][0]

        # Entry spread should be tracked
        self.assertGreater(position['entry_spread'], 0)
        self.assertEqual(position['entry_spread'], 1.0)  # Simple config base spread

    def test_exit_with_spread_adjustment(self):
        """Test that exit price is adjusted for spread"""
        # Entry at bar 10
        entry_triggered = [False]

        def entry_signal(i):
            if i == 10 and not entry_triggered[0]:
                entry_triggered[0] = True
                return True
            return False

        self.strategy.get_entry_signal = Mock(side_effect=entry_signal)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        # Exit at bar 20
        def check_exit(entry_idx, curr_idx, entry_price, sl, tp, runner_mode=False):
            if curr_idx == 20:
                return (True, 1.1050, "exit_indicator")
            return (False, None, None)

        self.strategy.check_exit = Mock(side_effect=check_exit)

        engine = BacktestEngine(
            strategy=self.strategy,
            initial_balance=10000,
            lot_size=0.01,
            spread_config=self.spread_config,
            symbol='EURUSD'
        )
        result = engine.run(self.price_data)

        position = result['positions'][0]

        # Exit spread should be tracked
        self.assertGreater(position['exit_spread'], 0)
        self.assertEqual(position['exit_spread'], 1.0)

    def test_partial_close_with_spread(self):
        """Test partial close includes spread cost"""
        entry_triggered = [False]

        def entry_signal(i):
            if i == 10 and not entry_triggered[0]:
                entry_triggered[0] = True
                return True
            return False

        self.strategy.get_entry_signal = Mock(side_effect=entry_signal)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        # Exit via TP at bar 20
        def check_exit(entry_idx, curr_idx, entry_price, sl, tp, runner_mode=False):
            if curr_idx == 20:
                return (True, 1.1050, "take_profit")
            return (False, None, None)

        self.strategy.check_exit = Mock(side_effect=check_exit)

        engine = BacktestEngine(
            strategy=self.strategy,
            initial_balance=10000,
            lot_size=0.01,
            spread_config=self.spread_config,
            symbol='EURUSD'
        )
        result = engine.run(self.price_data)

        position = result['positions'][0]

        # Should have TP1 hit with spread
        self.assertTrue(position['tp1_hit'])
        self.assertGreater(position['tp1_exit_spread'], 0)
        self.assertEqual(position['tp1_exit_spread'], 1.0)

    def test_total_spread_cost_tracked(self):
        """Test that total spread cost is tracked throughout trade"""
        entry_triggered = [False]

        def entry_signal(i):
            if i == 10 and not entry_triggered[0]:
                entry_triggered[0] = True
                return True
            return False

        self.strategy.get_entry_signal = Mock(side_effect=entry_signal)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        # TP1 at bar 20, then exit at bar 30
        def check_exit(entry_idx, curr_idx, entry_price, sl, tp, runner_mode=False):
            if curr_idx == 20:
                return (True, 1.1050, "take_profit")
            if curr_idx == 30:
                return (True, 1.1080, "exit_indicator")
            return (False, None, None)

        self.strategy.check_exit = Mock(side_effect=check_exit)

        engine = BacktestEngine(
            strategy=self.strategy,
            initial_balance=10000,
            lot_size=0.01,
            spread_config=self.spread_config,
            symbol='EURUSD'
        )
        result = engine.run(self.price_data)

        position = result['positions'][0]

        # Total spread = entry + TP1 partial (50%) + remainder exit (50%)
        # With simple config: 1.0 + (1.0 * 0.5) + (1.0 * 0.5) = 2.0
        expected_total = 1.0 + 0.5 + 0.5
        self.assertEqual(position['total_spread_cost'], expected_total)


class TestSpreadInMetrics(unittest.TestCase):
    """Test spread cost in performance metrics"""

    def test_metrics_include_spread_costs(self):
        """Test that metrics can include spread cost information"""
        # Create real positions with spread
        positions = []
        for i in range(3):
            pos = Position(
                entry_index=10,
                entry_price=1.1000,
                stop_loss=1.0900,
                take_profit=1.1100,
                lot_size=0.01,
                entry_spread=0.0001
            )
            pos.close(
                exit_index=20,
                exit_price=1.1100,
                exit_reason="take_profit",
                exit_spread=0.0001
            )
            positions.append(pos)

        # Calculate metrics
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        # The metrics should be calculated correctly
        self.assertEqual(metrics['total_trades'], 3)
        self.assertEqual(metrics['wins'], 3)

        # Note: Current metrics.py doesn't aggregate spread costs,
        # but individual positions track them. This test verifies
        # that spread tracking doesn't break metric calculation.

    def test_spread_cost_affects_profitability(self):
        """Test that spread costs are included in profit calculation"""
        # Position with spread should have lower profit than without
        entry_price = 1.1000
        exit_price = 1.1100

        # Without spread
        pos_no_spread = Position(
            entry_index=0,
            entry_price=entry_price,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01,
            entry_spread=0.0
        )
        pos_no_spread.close(
            exit_index=10,
            exit_price=exit_price,
            exit_reason="take_profit",
            exit_spread=0.0
        )

        # With spread
        pos_with_spread = Position(
            entry_index=0,
            entry_price=entry_price + 0.0001,  # Adjusted entry
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01,
            entry_spread=0.0001
        )
        pos_with_spread.close(
            exit_index=10,
            exit_price=exit_price - 0.0001,  # Adjusted exit
            exit_reason="take_profit",
            exit_spread=0.0001
        )

        # Position with spread should have lower profit
        self.assertGreater(pos_no_spread.profit, pos_with_spread.profit)


class TestSpreadConfigLoader(unittest.TestCase):
    """Test spread configuration loading"""

    def test_default_config(self):
        """Test that default config is valid"""
        loader = SpreadConfigLoader()
        config = loader.load_config()

        self.assertIn('multipliers', config)
        self.assertIn('symbols', config)
        self.assertIn('defaults', config)

    def test_get_base_spread_default(self):
        """Test getting base spread for unknown symbol returns default"""
        loader = SpreadConfigLoader()
        spread = loader.get_base_spread("UNKNOWN_SYMBOL")

        # Should return default
        default_spread = loader.load_config()['defaults']['base_spread']
        self.assertEqual(spread, default_spread)

    def test_session_multipliers(self):
        """Test session multiplier retrieval"""
        loader = SpreadConfigLoader()

        sessions = ['asian_open', 'london_open', 'ny_open', 'overnight']
        for session in sessions:
            multiplier = loader.get_session_multiplier(session)
            self.assertIsInstance(multiplier, float)
            self.assertGreater(multiplier, 0)

    def test_news_multipliers(self):
        """Test news multiplier retrieval"""
        loader = SpreadConfigLoader()

        impacts = ['high_impact', 'medium_impact']
        for impact in impacts:
            multiplier = loader.get_news_multiplier(impact)
            self.assertIsInstance(multiplier, float)
            self.assertGreater(multiplier, 0)

    def test_max_multiplier(self):
        """Test max multiplier retrieval"""
        loader = SpreadConfigLoader()
        max_mult = loader.get_max_multiplier()

        self.assertIsInstance(max_mult, float)
        self.assertGreater(max_mult, 0)


if __name__ == "__main__":
    unittest.main()
