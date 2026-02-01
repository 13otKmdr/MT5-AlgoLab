import unittest
import pandas as pd
import numpy as np
from unittest.mock import Mock

from StrategyFactory.backtesting.position import Position
from StrategyFactory.backtesting.metrics import PerformanceMetrics
from StrategyFactory.backtesting.engine import BacktestEngine


class TestPosition(unittest.TestCase):
    """Test Position class for trade tracking"""

    def setUp(self):
        self.position = Position(
            entry_index=10,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

    def test_position_initialization(self):
        """Test position is initialized correctly"""
        self.assertEqual(self.position.entry_index, 10)
        self.assertEqual(self.position.entry_price, 1.1000)
        self.assertEqual(self.position.stop_loss, 1.0900)
        self.assertEqual(self.position.take_profit, 1.1100)
        self.assertEqual(self.position.lot_size, 0.01)
        self.assertFalse(self.position.is_partial_closed)

    def test_partial_close(self):
        """Test partial position close at TP1"""
        self.position.close_partial(exit_index=15, exit_price=1.1050, percent=0.5)

        self.assertTrue(self.position.is_partial_closed)
        self.assertEqual(self.position.tp1_exit_index, 15)
        self.assertEqual(self.position.tp1_exit_price, 1.1050)
        self.assertGreater(self.position.tp1_pips, 0)
        self.assertGreater(self.position.tp1_profit, 0)

    def test_full_close_without_partial(self):
        """Test full position close without prior partial"""
        self.position.close(exit_index=20, exit_price=1.1050, exit_reason="take_profit")

        self.assertTrue(self.position.is_closed)
        self.assertEqual(self.position.exit_index, 20)
        self.assertEqual(self.position.exit_price, 1.1050)
        self.assertEqual(self.position.exit_reason, "take_profit")
        self.assertFalse(self.position.is_partial_closed)
        # Full lot size should be used
        expected_pips = (1.1050 - 1.1000) * 10000
        self.assertAlmostEqual(self.position.pips, expected_pips, places=1)

    def test_full_close_after_partial(self):
        """Test closing remainder after partial close"""
        # First close partial
        self.position.close_partial(exit_index=15, exit_price=1.1050, percent=0.5)

        # Then close remainder
        self.position.close(exit_index=25, exit_price=1.1080, exit_reason="exit_indicator")

        self.assertTrue(self.position.is_closed)
        self.assertTrue(self.position.is_partial_closed)
        self.assertEqual(self.position.exit_index, 25)

        # Should have both tp1 and runner profit
        self.assertGreater(self.position.tp1_profit, 0)
        self.assertGreater(self.position.runner_profit, 0)

    def test_get_hold_time(self):
        """Test hold time calculation"""
        self.position.close(exit_index=25, exit_price=1.1050, exit_reason="stop_loss")
        hold_time = self.position.get_hold_time()

        self.assertEqual(hold_time, 15)  # 25 - 10

    def test_is_winner_profitable(self):
        """Test is_winner returns True for profitable trade"""
        self.position.close(exit_index=20, exit_price=1.1100, exit_reason="take_profit")
        self.assertTrue(self.position.is_winner())

    def test_is_winner_loss(self):
        """Test is_winner returns False for losing trade"""
        self.position.close(exit_index=20, exit_price=1.0950, exit_reason="stop_loss")
        self.assertFalse(self.position.is_winner())

    def test_to_dict(self):
        """Test position serialization to dictionary"""
        self.position.close_partial(exit_index=15, exit_price=1.1050, percent=0.5)
        self.position.close(exit_index=25, exit_price=1.1080, exit_reason="exit_indicator")

        pos_dict = self.position.to_dict()

        self.assertIsInstance(pos_dict, dict)
        self.assertEqual(pos_dict['entry_index'], 10)
        self.assertEqual(pos_dict['entry_price'], 1.1000)
        self.assertEqual(pos_dict['exit_index'], 25)
        self.assertTrue(pos_dict['tp1_hit'])
        self.assertIsInstance(pos_dict['profit'], float)


class TestPerformanceMetrics(unittest.TestCase):
    """Test PerformanceMetrics calculator"""

    def test_empty_positions(self):
        """Test metrics with no positions"""
        metrics = PerformanceMetrics.calculate_metrics([], initial_balance=10000)

        self.assertEqual(metrics['total_trades'], 0)
        self.assertEqual(metrics['wins'], 0)
        self.assertEqual(metrics['losses'], 0)
        self.assertEqual(metrics['win_rate'], 0.0)
        self.assertEqual(metrics['total_profit'], 0.0)

    def test_single_winning_trade(self):
        """Test metrics with single winning trade"""
        position = Mock()
        position.is_winner.return_value = True
        position.profit = 100.0
        position.pips = 50.0
        position.get_hold_time.return_value = 10

        metrics = PerformanceMetrics.calculate_metrics([position], initial_balance=10000)

        self.assertEqual(metrics['total_trades'], 1)
        self.assertEqual(metrics['wins'], 1)
        self.assertEqual(metrics['win_rate'], 1.0)
        self.assertEqual(metrics['total_profit'], 100.0)
        self.assertEqual(metrics['total_pips'], 50.0)

    def test_single_losing_trade(self):
        """Test metrics with single losing trade"""
        position = Mock()
        position.is_winner.return_value = False
        position.profit = -50.0
        position.pips = -25.0
        position.get_hold_time.return_value = 5

        metrics = PerformanceMetrics.calculate_metrics([position], initial_balance=10000)

        self.assertEqual(metrics['total_trades'], 1)
        self.assertEqual(metrics['losses'], 1)
        self.assertEqual(metrics['win_rate'], 0.0)
        self.assertEqual(metrics['total_profit'], -50.0)

    def test_mixed_trades(self):
        """Test metrics with mix of wins and losses"""
        positions = []
        # 3 winners
        for i in range(3):
            pos = Mock()
            pos.is_winner.return_value = True
            pos.profit = 100.0
            pos.pips = 50.0
            pos.get_hold_time.return_value = 10
            positions.append(pos)

        # 2 losers
        for i in range(2):
            pos = Mock()
            pos.is_winner.return_value = False
            pos.profit = -50.0
            pos.pips = -25.0
            pos.get_hold_time.return_value = 5
            positions.append(pos)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertEqual(metrics['total_trades'], 5)
        self.assertEqual(metrics['wins'], 3)
        self.assertEqual(metrics['losses'], 2)
        self.assertEqual(metrics['win_rate'], 0.6)
        self.assertEqual(metrics['total_profit'], 200.0)  # 3*100 - 2*50

    def test_profit_factor(self):
        """Test profit factor calculation"""
        positions = []
        # Gross profit: 300
        for i in range(3):
            pos = Mock()
            pos.is_winner.return_value = True
            pos.profit = 100.0
            pos.pips = 50.0
            pos.get_hold_time.return_value = 10
            positions.append(pos)

        # Gross loss: 150
        for i in range(2):
            pos = Mock()
            pos.is_winner.return_value = False
            pos.profit = -75.0
            pos.pips = -30.0
            pos.get_hold_time.return_value = 5
            positions.append(pos)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        # PF = Gross Profit / Gross Loss = 300 / 150 = 2.0
        self.assertEqual(metrics['profit_factor'], 2.0)

    def test_edge_score(self):
        """Test edge score calculation (win_rate * 2 - 1)"""
        positions = []
        for i in range(7):  # 70% win rate
            pos = Mock()
            pos.is_winner.return_value = True
            pos.profit = 100.0
            pos.pips = 50.0
            pos.get_hold_time.return_value = 10
            positions.append(pos)

        for i in range(3):
            pos = Mock()
            pos.is_winner.return_value = False
            pos.profit = -50.0
            pos.pips = -25.0
            pos.get_hold_time.return_value = 5
            positions.append(pos)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        # Edge = 0.7 * 2 - 1 = 0.4
        self.assertAlmostEqual(metrics['edge_score'], 0.4, places=2)

    def test_max_drawdown(self):
        """Test maximum drawdown calculation"""
        positions = [
            Mock(is_winner=Mock(return_value=True), profit=100.0, pips=50.0, get_hold_time=Mock(return_value=10)),
            Mock(is_winner=Mock(return_value=True), profit=100.0, pips=50.0, get_hold_time=Mock(return_value=10)),
            Mock(is_winner=Mock(return_value=False), profit=-150.0, pips=-75.0, get_hold_time=Mock(return_value=5)),
            Mock(is_winner=Mock(return_value=True), profit=50.0, pips=25.0, get_hold_time=Mock(return_value=10)),
        ]

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        # Balance: 10000 -> 10100 -> 10200 -> 10050 -> 10100
        # Max balance: 10200
        # Max drawdown: 10200 - 10050 = 150
        self.assertGreater(metrics['max_drawdown'], 0)
        self.assertGreater(metrics['max_drawdown_pct'], 0)


class TestBacktestEngine(unittest.TestCase):
    """Test BacktestEngine trade simulation"""

    def setUp(self):
        """Create mock strategy and sample price data"""
        # Create mock strategy
        self.strategy = Mock()
        self.strategy.get_strategy_info.return_value = {
            'name': 'TestStrategy',
            'parameters': {}
        }

        # Create sample price data
        np.random.seed(42)
        n_bars = 100
        self.price_data = pd.DataFrame({
            'open': np.random.uniform(1.1000, 1.1100, n_bars),
            'high': np.random.uniform(1.1100, 1.1200, n_bars),
            'low': np.random.uniform(1.0900, 1.1000, n_bars),
            'close': np.random.uniform(1.1000, 1.1100, n_bars),
            'volume': np.random.randint(1000, 10000, n_bars)
        })

        # Setup strategy mock methods
        self.strategy.calculate_indicators = Mock()
        self.strategy.get_entry_signal = Mock(return_value=False)
        self.strategy.check_exit = Mock(return_value=(False, None, None))

    def test_engine_initialization(self):
        """Test engine initialization"""
        engine = BacktestEngine(
            strategy=self.strategy,
            initial_balance=10000,
            lot_size=0.01
        )

        self.assertEqual(engine.initial_balance, 10000)
        self.assertEqual(engine.lot_size, 0.01)
        self.assertEqual(len(engine.positions), 0)
        self.assertIsNone(engine.current_position)

    def test_run_with_no_trades(self):
        """Test backtest run with no entry signals"""
        self.strategy.get_entry_signal = Mock(return_value=False)

        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data)

        self.assertEqual(len(result['positions']), 0)
        self.assertEqual(result['initial_balance'], 10000)
        self.assertEqual(result['final_balance'], 10000)
        self.assertEqual(result['metrics']['total_trades'], 0)

    def test_run_with_single_trade(self):
        """Test backtest with single trade that exits at end of data"""
        # Entry signal at bar 10
        self.strategy.get_entry_signal = Mock(side_effect=lambda i: i == 10)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data)

        # Should have one position
        self.assertEqual(len(result['positions']), 1)
        self.assertEqual(result['metrics']['total_trades'], 1)

        # Position should be closed at end of data
        position = result['positions'][0]
        self.assertEqual(position['exit_reason'], 'end_of_data')

    def test_run_with_tp1_exit(self):
        """Test trade that hits take profit (partial close)"""
        # Entry at bar 10
        entry_triggered = [False]

        def entry_signal(i):
            if i == 10 and not entry_triggered[0]:
                entry_triggered[0] = True
                return True
            return False

        self.strategy.get_entry_signal = Mock(side_effect=entry_signal)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        # Exit at bar 15 via TP
        def check_exit(entry_idx, curr_idx, entry_price, sl, tp):
            if curr_idx == 15:
                return (True, 1.1050, "take_profit")  # Below TP but triggers partial
            return (False, None, None)

        self.strategy.check_exit = Mock(side_effect=check_exit)

        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data)

        self.assertEqual(len(result['positions']), 1)
        position = result['positions'][0]
        self.assertTrue(position['tp1_hit'])

    def test_run_with_stop_loss_exit(self):
        """Test trade that hits stop loss"""
        entry_triggered = [False]

        def entry_signal(i):
            if i == 10 and not entry_triggered[0]:
                entry_triggered[0] = True
                return True
            return False

        self.strategy.get_entry_signal = Mock(side_effect=entry_signal)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        # Exit at bar 15 via SL
        def check_exit(entry_idx, curr_idx, entry_price, sl, tp):
            if curr_idx == 15:
                return (True, 1.0850, "stop_loss")
            return (False, None, None)

        self.strategy.check_exit = Mock(side_effect=check_exit)

        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data)

        self.assertEqual(len(result['positions']), 1)
        position = result['positions'][0]
        self.assertEqual(position['exit_reason'], 'stop_loss')

    def test_run_with_multiple_trades(self):
        """Test backtest with multiple sequential trades"""
        entry_times = [10, 30, 50]
        entry_count = [0]

        def entry_signal(i):
            if i in entry_times and entry_count[0] < len(entry_times):
                entry_count[0] += 1
                return True
            return False

        self.strategy.get_entry_signal = Mock(side_effect=entry_signal)
        self.strategy.get_exit_levels = Mock(return_value=(1.0900, 1.1100))

        # Exit each trade after 5 bars
        current_entry = [None]

        def check_exit(entry_idx, curr_idx, entry_price, sl, tp):
            if current_entry[0] is not None and curr_idx - current_entry[0] >= 5:
                current_entry[0] = None
                return (True, 1.1050, "exit_indicator")
            if curr_idx in entry_times:
                current_entry[0] = curr_idx
            return (False, None, None)

        self.strategy.check_exit = Mock(side_effect=check_exit)

        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data)

        self.assertEqual(len(result['positions']), 3)
        self.assertEqual(result['metrics']['total_trades'], 3)

    def test_in_sample_split(self):
        """Test in-sample data split"""
        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data, split_ratio=0.7, split_type='in_sample')

        # Should use first 70 bars
        self.assertEqual(result['data_info']['bars'], 70)
        self.assertEqual(result['data_info']['split_type'], 'in_sample')

    def test_out_of_sample_split(self):
        """Test out-of-sample data split"""
        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data, split_ratio=0.7, split_type='out_of_sample')

        # Should use last 30 bars
        self.assertEqual(result['data_info']['bars'], 30)
        self.assertEqual(result['data_info']['split_type'], 'out_of_sample')

    def test_full_data_no_split(self):
        """Test full data without split"""
        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data)

        # Should use all 100 bars
        self.assertEqual(result['data_info']['bars'], 100)
        self.assertEqual(result['data_info']['split_type'], 'full')

    def test_strategy_indicators_calculated(self):
        """Test that strategy indicators are calculated"""
        engine = BacktestEngine(self.strategy, initial_balance=10000)
        engine.run(self.price_data)

        self.strategy.calculate_indicators.assert_called_once()

    def test_result_structure(self):
        """Test that result contains all expected fields"""
        engine = BacktestEngine(self.strategy, initial_balance=10000)
        result = engine.run(self.price_data)

        # Check all expected keys
        expected_keys = ['strategy_info', 'metrics', 'positions', 'initial_balance',
                        'final_balance', 'data_info']

        for key in expected_keys:
            self.assertIn(key, result)


if __name__ == "__main__":
    unittest.main()
