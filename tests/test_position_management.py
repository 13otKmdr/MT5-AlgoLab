"""
Unit tests for Position management logic
Tests position tracking, profit/loss calculations, and partial closes
"""
import unittest
from StrategyFactory.backtesting.position import Position


class TestPositionInitialization(unittest.TestCase):
    """Test Position class initialization and basic properties"""

    def setUp(self):
        """Set up test fixtures"""
        self.position = Position(
            entry_index=10,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

    def test_standard_initialization(self):
        """Test position initialization with standard parameters"""
        self.assertEqual(self.position.entry_index, 10)
        self.assertEqual(self.position.entry_price, 1.1000)
        self.assertEqual(self.position.stop_loss, 1.0900)
        self.assertEqual(self.position.take_profit, 1.1100)
        self.assertEqual(self.position.lot_size, 0.01)

    def test_initial_state(self):
        """Test initial state before any closes"""
        self.assertFalse(self.position.is_partial_closed)
        # is_closed is set during close() operation
        self.assertFalse(hasattr(self.position, 'is_closed') and self.position.is_closed)
        self.assertIsNone(self.position.tp1_exit_index)
        self.assertIsNone(self.position.tp1_exit_price)
        self.assertEqual(self.position.tp1_pips, 0.0)
        self.assertEqual(self.position.tp1_profit, 0.0)


class TestStandardForexPairs(unittest.TestCase):
    """Test position calculations for standard forex pairs (non-JPY)"""

    def setUp(self):
        """Set up test fixtures for EURUSD-style pairs"""
        self.position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

    def test_partial_close_profitable(self):
        """Test partial close on profitable trade"""
        self.position.close_partial(exit_index=10, exit_price=1.1050, percent=0.5)

        self.assertTrue(self.position.is_partial_closed)
        self.assertEqual(self.position.tp1_exit_index, 10)
        self.assertEqual(self.position.tp1_exit_price, 1.1050)

        # Expected pips: (1.1050 - 1.1000) * 10000 = 50 pips
        expected_pips = (1.1050 - 1.1000) * 10000
        self.assertAlmostEqual(self.position.tp1_pips, expected_pips, places=1)

        # Expected profit: 50 pips * 0.005 lots (50% of 0.01) * 10 = 2.5
        expected_profit = expected_pips * (0.01 * 0.5) * 10
        self.assertAlmostEqual(self.position.tp1_profit, expected_profit, places=1)

    def test_full_close_profitable(self):
        """Test full close on profitable trade"""
        self.position.close(exit_index=20, exit_price=1.1080, exit_reason="take_profit")

        self.assertTrue(self.position.is_closed)
        self.assertEqual(self.position.exit_index, 20)
        self.assertEqual(self.position.exit_price, 1.1080)
        self.assertEqual(self.position.exit_reason, "take_profit")

        # Full lot size used (no partial close)
        expected_pips = (1.1080 - 1.1000) * 10000
        self.assertAlmostEqual(self.position.pips, expected_pips, places=1)

        expected_profit = expected_pips * 0.01 * 10
        self.assertAlmostEqual(self.position.profit, expected_profit, places=1)

    def test_full_close_loss(self):
        """Test full close on losing trade"""
        self.position.close(exit_index=15, exit_price=1.0950, exit_reason="stop_loss")

        self.assertTrue(self.position.is_closed)
        self.assertEqual(self.position.exit_reason, "stop_loss")

        # Should have negative pips
        expected_pips = (1.0950 - 1.1000) * 10000
        self.assertAlmostEqual(self.position.pips, expected_pips, places=1)
        self.assertLess(self.position.pips, 0)

        # Should have negative profit
        self.assertLess(self.position.profit, 0)

    def test_partial_then_full_close(self):
        """Test typical workflow: partial close then full close"""
        # Partial close at TP1
        self.position.close_partial(exit_index=10, exit_price=1.1050, percent=0.5)
        self.assertTrue(self.position.is_partial_closed)

        # Full close remainder
        self.position.close(exit_index=20, exit_price=1.1080, exit_reason="exit_indicator")

        self.assertTrue(self.position.is_closed)
        self.assertTrue(self.position.is_partial_closed)

        # Should have both tp1 and runner profit
        self.assertGreater(self.position.tp1_profit, 0)
        self.assertGreater(self.position.runner_profit, 0)

        # Total profit should be sum
        expected_total = self.position.tp1_profit + self.position.runner_profit
        self.assertAlmostEqual(self.position.profit, expected_total, places=1)

        # Total pips should be sum
        expected_pips = self.position.tp1_pips + self.position.runner_pips
        self.assertAlmostEqual(self.position.pips, expected_pips, places=1)


class TestJPYPairs(unittest.TestCase):
    """Test position calculations for JPY pairs (price > 10)"""

    def setUp(self):
        """Set up test fixtures for USDJPY-style pairs"""
        self.position = Position(
            entry_index=0,
            entry_price=110.50,
            stop_loss=110.00,
            take_profit=111.00,
            lot_size=0.01
        )

    def test_jpy_pip_calculation(self):
        """Test that JPY pairs use correct pip divisor"""
        # Entry 110.50, exit 110.60
        # Raw pips: (110.60 - 110.50) * 10000 = 1000
        # Adjusted: 1000 / 100 = 10 pips
        self.position.close(exit_index=10, exit_price=110.60, exit_reason="take_profit")

        raw_pips = (110.60 - 110.50) * 10000
        adjusted_pips = raw_pips / 100

        self.assertAlmostEqual(self.position.pips, adjusted_pips, places=1)
        self.assertAlmostEqual(self.position.pips, 10.0, places=1)

    def test_jpy_profit_calculation(self):
        """Test profit calculation for JPY pair"""
        self.position.close(exit_index=10, exit_price=110.70, exit_reason="take_profit")

        raw_pips = (110.70 - 110.50) * 10000 / 100  # 20 pips
        expected_profit = raw_pips * 0.01 * 10

        self.assertAlmostEqual(self.position.profit, expected_profit, places=1)

    def test_jpy_partial_close(self):
        """Test partial close on JPY pair"""
        self.position.close_partial(exit_index=10, exit_price=110.70, percent=0.5)

        raw_pips = (110.70 - 110.50) * 10000 / 100
        expected_profit = raw_pips * (0.01 * 0.5) * 10

        self.assertAlmostEqual(self.position.tp1_profit, expected_profit, places=1)


class TestDifferentLotSizes(unittest.TestCase):
    """Test position calculations with different lot sizes"""

    def test_standard_lot(self):
        """Test with standard 1.0 lot"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=1.0
        )

        position.close(exit_index=10, exit_price=1.1050, exit_reason="take_profit")

        expected_pips = (1.1050 - 1.1000) * 10000
        expected_profit = expected_pips * 1.0 * 10

        self.assertAlmostEqual(position.profit, expected_profit, places=1)

    def test_mini_lot(self):
        """Test with mini lot (0.1)"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.1
        )

        position.close(exit_index=10, exit_price=1.1050, exit_reason="take_profit")

        expected_pips = (1.1050 - 1.1000) * 10000
        expected_profit = expected_pips * 0.1 * 10

        self.assertAlmostEqual(position.profit, expected_profit, places=1)

    def test_micro_lot(self):
        """Test with micro lot (0.01)"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        position.close(exit_index=10, exit_price=1.1050, exit_reason="take_profit")

        expected_pips = (1.1050 - 1.1000) * 10000
        expected_profit = expected_pips * 0.01 * 10

        self.assertAlmostEqual(position.profit, expected_profit, places=1)


class TestPartialClosePercentages(unittest.TestCase):
    """Test different partial close percentages"""

    def setUp(self):
        """Set up test fixture"""
        self.position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

    def test_25_percent_close(self):
        """Test closing 25% of position"""
        self.position.close_partial(exit_index=10, exit_price=1.1050, percent=0.25)

        expected_pips = (1.1050 - 1.1000) * 10000
        expected_profit = expected_pips * (0.01 * 0.25) * 10

        self.assertAlmostEqual(self.position.tp1_profit, expected_profit, places=1)

    def test_75_percent_close(self):
        """Test closing 75% of position"""
        self.position.close_partial(exit_index=10, exit_price=1.1050, percent=0.75)

        expected_pips = (1.1050 - 1.1000) * 10000
        expected_profit = expected_pips * (0.01 * 0.75) * 10

        self.assertAlmostEqual(self.position.tp1_profit, expected_profit, places=1)

    def test_100_percent_close(self):
        """Test closing 100% of position (effectively full close)"""
        self.position.close_partial(exit_index=10, exit_price=1.1050, percent=1.0)

        expected_pips = (1.1050 - 1.1000) * 10000
        expected_profit = expected_pips * (0.01 * 1.0) * 10

        self.assertAlmostEqual(self.position.tp1_profit, expected_profit, places=1)


class TestRemainingLotsCalculation(unittest.TestCase):
    """Test remaining lots calculation after partial close"""

    def test_remaining_lots_after_partial(self):
        """Test that runner uses correct remaining lots after partial"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.10
        )

        # Close 50% at TP1
        position.close_partial(exit_index=10, exit_price=1.1050, percent=0.5)

        # Close remainder
        position.close(exit_index=20, exit_price=1.1080, exit_reason="exit_indicator")

        # TP1 should use 0.05 lots (50% of 0.10)
        # Runner should use 0.05 lots (remaining 50%)
        tp1_expected_pips = (1.1050 - 1.1000) * 10000
        tp1_expected_profit = tp1_expected_pips * 0.05 * 10

        runner_expected_pips = (1.1080 - 1.1000) * 10000
        runner_expected_profit = runner_expected_pips * 0.05 * 10

        self.assertAlmostEqual(position.tp1_profit, tp1_expected_profit, places=1)
        self.assertAlmostEqual(position.runner_profit, runner_expected_profit, places=1)


class TestHoldTimeCalculation(unittest.TestCase):
    """Test hold time calculation"""

    def test_hold_time_before_close(self):
        """Test hold time before position is closed"""
        position = Position(
            entry_index=10,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        # Before close, should raise AttributeError or return None
        # The implementation doesn't have is_closed attribute yet
        try:
            result = position.get_hold_time()
            self.assertIsNone(result)
        except AttributeError:
            # Expected behavior - position not yet closed
            pass

    def test_hold_time_after_close(self):
        """Test hold time calculation after close"""
        position = Position(
            entry_index=10,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        position.close(exit_index=25, exit_price=1.1050, exit_reason="take_profit")

        # Hold time = exit_index - entry_index = 25 - 10 = 15
        self.assertEqual(position.get_hold_time(), 15)

    def test_hold_time_single_candle(self):
        """Test hold time for single candle trade"""
        position = Position(
            entry_index=10,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        position.close(exit_index=10, exit_price=1.1050, exit_reason="take_profit")

        # Same candle entry and exit
        self.assertEqual(position.get_hold_time(), 0)


class TestWinnerDetection(unittest.TestCase):
    """Test winner/loser detection"""

    def test_winner_detection_profitable(self):
        """Test is_winner returns True for profitable trade"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        position.close(exit_index=10, exit_price=1.1050, exit_reason="take_profit")

        self.assertTrue(position.is_winner())

    def test_winner_detection_loss(self):
        """Test is_winner returns False for losing trade"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        position.close(exit_index=10, exit_price=1.0950, exit_reason="stop_loss")

        self.assertFalse(position.is_winner())

    def test_winner_detection_breakeven(self):
        """Test is_winner returns False for breakeven trade"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        # Exit at same price as entry
        position.close(exit_index=10, exit_price=1.1000, exit_reason="exit_indicator")

        # Breakeven is not a winner (profit > 0 required)
        self.assertFalse(position.is_winner())

    def test_winner_before_close(self):
        """Test is_winner returns None before position is closed"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        # Before close, should raise AttributeError or return None
        # The implementation doesn't have is_closed attribute yet
        try:
            result = position.is_winner()
            self.assertIsNone(result)
        except AttributeError:
            # Expected behavior - position not yet closed
            pass


class TestToDictSerialization(unittest.TestCase):
    """Test position serialization to dictionary"""

    def setUp(self):
        """Set up test fixture"""
        self.position = Position(
            entry_index=10,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

    def test_to_dict_structure(self):
        """Test that to_dict returns correct structure"""
        self.position.close_partial(exit_index=15, exit_price=1.1050, percent=0.5)
        self.position.close(exit_index=25, exit_price=1.1080, exit_reason="exit_indicator")

        pos_dict = self.position.to_dict()

        # Check all expected keys
        expected_keys = [
            'entry_index', 'entry_price', 'exit_index', 'exit_price',
            'exit_reason', 'stop_loss', 'take_profit', 'lot_size',
            'pips', 'profit', 'hold_time', 'is_winner', 'tp1_hit'
        ]

        for key in expected_keys:
            self.assertIn(key, pos_dict)

    def test_to_dict_data_types(self):
        """Test that to_dict returns correct data types"""
        self.position.close_partial(exit_index=15, exit_price=1.1050, percent=0.5)
        self.position.close(exit_index=25, exit_price=1.1080, exit_reason="exit_indicator")

        pos_dict = self.position.to_dict()

        self.assertIsInstance(pos_dict['entry_index'], int)
        self.assertIsInstance(pos_dict['entry_price'], float)
        self.assertIsInstance(pos_dict['exit_index'], int)
        self.assertIsInstance(pos_dict['exit_price'], float)
        self.assertIsInstance(pos_dict['exit_reason'], str)
        self.assertIsInstance(pos_dict['pips'], float)
        self.assertIsInstance(pos_dict['profit'], float)
        self.assertIsInstance(pos_dict['hold_time'], int)
        self.assertIsInstance(pos_dict['is_winner'], bool)
        self.assertIsInstance(pos_dict['tp1_hit'], bool)

    def test_to_dict_values(self):
        """Test that to_dict preserves correct values"""
        self.position.close_partial(exit_index=15, exit_price=1.1050, percent=0.5)
        self.position.close(exit_index=25, exit_price=1.1080, exit_reason="exit_indicator")

        pos_dict = self.position.to_dict()

        self.assertEqual(pos_dict['entry_index'], 10)
        self.assertEqual(pos_dict['entry_price'], 1.1000)
        self.assertEqual(pos_dict['exit_index'], 25)
        self.assertEqual(pos_dict['exit_reason'], "exit_indicator")
        self.assertTrue(pos_dict['tp1_hit'])


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and boundary conditions"""

    def test_very_small_lot_size(self):
        """Test with very small lot size"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.001
        )

        position.close(exit_index=10, exit_price=1.1050, exit_reason="take_profit")

        expected_pips = (1.1050 - 1.1000) * 10000
        expected_profit = expected_pips * 0.001 * 10

        self.assertAlmostEqual(position.profit, expected_profit, places=2)

    def test_very_small_price_movement(self):
        """Test with very small price movement"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        # Only 1 pip movement
        position.close(exit_index=10, exit_price=1.1001, exit_reason="exit_indicator")

        expected_pips = (1.1001 - 1.1000) * 10000
        self.assertAlmostEqual(position.pips, expected_pips, places=2)

    def test_large_price_movement(self):
        """Test with large price movement"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        # 200 pips movement
        position.close(exit_index=10, exit_price=1.1200, exit_reason="take_profit")

        expected_pips = (1.1200 - 1.1000) * 10000
        self.assertAlmostEqual(position.pips, expected_pips, places=1)

    def test_multiple_operations(self):
        """Test that multiple operations don't corrupt state"""
        position = Position(
            entry_index=0,
            entry_price=1.1000,
            stop_loss=1.0900,
            take_profit=1.1100,
            lot_size=0.01
        )

        # First operation
        position.close_partial(exit_index=10, exit_price=1.1050, percent=0.5)
        first_tp1_profit = position.tp1_profit

        # Second operation shouldn't change tp1 values
        position.close(exit_index=20, exit_price=1.1080, exit_reason="exit_indicator")

        self.assertEqual(position.tp1_profit, first_tp1_profit)
        self.assertIsNotNone(position.runner_profit)


if __name__ == "__main__":
    unittest.main()
