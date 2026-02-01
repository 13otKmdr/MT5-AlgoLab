"""
Unit tests for PerformanceMetrics
"""
import unittest
from StrategyFactory.backtesting.metrics import PerformanceMetrics
from StrategyFactory.backtesting.position import Position


class TestPerformanceMetricsCalculation(unittest.TestCase):
    """Comprehensive tests for PerformanceMetrics calculator"""

    def test_calculate_metrics_with_empty_list(self):
        """Test metrics calculation with empty positions list"""
        metrics = PerformanceMetrics.calculate_metrics([])

        self.assertEqual(metrics["total_trades"], 0)
        self.assertEqual(metrics["wins"], 0)
        self.assertEqual(metrics["losses"], 0)
        self.assertEqual(metrics["win_rate"], 0.0)
        self.assertEqual(metrics["total_pips"], 0.0)
        self.assertEqual(metrics["avg_pips"], 0.0)
        self.assertEqual(metrics["edge_score"], 0.0)
        self.assertEqual(metrics["total_profit"], 0.0)
        self.assertEqual(metrics["max_drawdown"], 0.0)
        self.assertEqual(metrics["max_drawdown_pct"], 0.0)
        self.assertEqual(metrics["sharpe_ratio"], 0.0)
        self.assertEqual(metrics["profit_factor"], 0.0)

    def test_calculate_metrics_with_sample_positions(self):
        """Test metrics calculation with sample positions"""
        positions = self._create_sample_positions()
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertEqual(metrics["total_trades"], 3)
        self.assertEqual(metrics["wins"], 2)
        self.assertEqual(metrics["losses"], 1)
        self.assertAlmostEqual(metrics["win_rate"], 0.6667, places=3)
        self.assertAlmostEqual(metrics["edge_score"], 0.3333, places=3)
        self.assertIn("profit_factor", metrics)
        self.assertIn("sharpe_ratio", metrics)
        self.assertIn("max_drawdown", metrics)
        self.assertIn("max_drawdown_pct", metrics)

    def test_calculate_metrics_all_wins(self):
        """Test metrics calculation with all winning positions"""
        positions = []
        for i in range(5):
            pos = Position(
                entry_index=i*10,
                entry_price=1.1000 + (i * 0.001),
                stop_loss=1.0950 + (i * 0.001),
                take_profit=1.1100 + (i * 0.001),
                lot_size=0.01
            )
            pos.close_partial(exit_index=i*10+5, exit_price=1.1080 + (i * 0.001), percent=0.5)
            pos.close(exit_index=i*10+10, exit_price=1.1120 + (i * 0.001), exit_reason="take_profit")
            positions.append(pos)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertEqual(metrics["total_trades"], 5)
        self.assertEqual(metrics["wins"], 5)
        self.assertEqual(metrics["losses"], 0)
        self.assertEqual(metrics["win_rate"], 1.0)
        self.assertEqual(metrics["edge_score"], 1.0)
        self.assertGreater(metrics["total_profit"], 0)
        self.assertGreater(metrics["profit_factor"], 0)
        self.assertEqual(metrics["consecutive_wins"], 5)
        self.assertEqual(metrics["consecutive_losses"], 0)

    def test_calculate_metrics_all_losses(self):
        """Test metrics calculation with all losing positions"""
        positions = []
        for i in range(3):
            pos = Position(
                entry_index=i*10,
                entry_price=1.1000 + (i * 0.001),
                stop_loss=1.0950 + (i * 0.001),
                take_profit=1.1100 + (i * 0.001),
                lot_size=0.01
            )
            pos.close_partial(exit_index=i*10+3, exit_price=1.0970 + (i * 0.001), percent=0.5)
            pos.close(exit_index=i*10+5, exit_price=1.0940 + (i * 0.001), exit_reason="stop_loss")
            positions.append(pos)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertEqual(metrics["total_trades"], 3)
        self.assertEqual(metrics["wins"], 0)
        self.assertEqual(metrics["losses"], 3)
        self.assertEqual(metrics["win_rate"], 0.0)
        self.assertEqual(metrics["edge_score"], -1.0)
        self.assertLess(metrics["total_profit"], 0)
        self.assertEqual(metrics["profit_factor"], 0.0)
        self.assertEqual(metrics["consecutive_wins"], 0)
        self.assertEqual(metrics["consecutive_losses"], 3)

    def test_profit_factor_calculation(self):
        """Test profit factor calculation"""
        positions = self._create_sample_positions()
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        # Verify profit factor components exist
        self.assertIn("profit_factor", metrics)
        self.assertIn("gross_profit", metrics)
        self.assertIn("gross_loss", metrics)

        if metrics["gross_loss"] > 0:
            expected_pf = metrics["gross_profit"] / metrics["gross_loss"]
            self.assertAlmostEqual(metrics["profit_factor"], expected_pf, places=3)

    def test_drawdown_calculation(self):
        """Test drawdown calculation"""
        positions = []

        # Win
        pos1 = Position(entry_index=0, entry_price=1.1000, stop_loss=1.0950, take_profit=1.1100, lot_size=0.1)
        pos1.close(exit_index=5, exit_price=1.1100, exit_reason="take_profit")
        positions.append(pos1)

        # Loss (creates drawdown)
        pos2 = Position(entry_index=10, entry_price=1.1100, stop_loss=1.1050, take_profit=1.1200, lot_size=0.1)
        pos2.close(exit_index=15, exit_price=1.1050, exit_reason="stop_loss")
        positions.append(pos2)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertIn("max_drawdown", metrics)
        self.assertIn("max_drawdown_pct", metrics)
        self.assertGreaterEqual(metrics["max_drawdown"], 0)
        self.assertGreaterEqual(metrics["max_drawdown_pct"], 0)

    def test_sharpe_ratio_calculation(self):
        """Test Sharpe ratio calculation"""
        positions = self._create_sample_positions()
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertIn("sharpe_ratio", metrics)
        self.assertIsInstance(metrics["sharpe_ratio"], float)

    def test_recovery_factor_calculation(self):
        """Test recovery factor calculation"""
        positions = self._create_sample_positions()
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertIn("recovery_factor", metrics)
        self.assertIsInstance(metrics["recovery_factor"], float)

        # Recovery factor = total_profit / max_drawdown
        if metrics["max_drawdown"] > 0:
            expected_rf = metrics["total_profit"] / metrics["max_drawdown"]
            self.assertAlmostEqual(metrics["recovery_factor"], expected_rf, places=3)
        else:
            self.assertEqual(metrics["recovery_factor"], 0.0)

    def test_hold_time_metrics(self):
        """Test hold time metrics calculation"""
        positions = self._create_sample_positions()
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertIn("avg_hold_time", metrics)
        self.assertIn("max_hold_time", metrics)
        self.assertGreater(metrics["avg_hold_time"], 0)
        self.assertGreater(metrics["max_hold_time"], 0)
        self.assertGreaterEqual(metrics["max_hold_time"], metrics["avg_hold_time"])

    def test_consecutive_wins_losses(self):
        """Test consecutive wins/losses calculation"""
        positions = []

        # 3 consecutive wins
        for i in range(3):
            pos = Position(entry_index=i*10, entry_price=1.1000, stop_loss=1.0950, take_profit=1.1100, lot_size=0.01)
            pos.close(exit_index=i*10+5, exit_price=1.1100, exit_reason="take_profit")
            positions.append(pos)

        # 2 consecutive losses
        for i in range(2):
            pos = Position(entry_index=30+i*10, entry_price=1.1100, stop_loss=1.1050, take_profit=1.1200, lot_size=0.01)
            pos.close(exit_index=30+i*10+5, exit_price=1.1050, exit_reason="stop_loss")
            positions.append(pos)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertEqual(metrics["consecutive_wins"], 3)
        self.assertEqual(metrics["consecutive_losses"], 2)

    def test_final_balance_and_return(self):
        """Test final balance and return percentage"""
        positions = self._create_sample_positions()
        initial_balance = 10000
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=initial_balance)

        self.assertIn("final_balance", metrics)
        self.assertIn("return_pct", metrics)

        # Final balance should equal initial + total profit
        expected_final = initial_balance + metrics["total_profit"]
        self.assertAlmostEqual(metrics["final_balance"], expected_final, places=3)

        # Return percentage should match calculation
        expected_return = ((metrics["final_balance"] - initial_balance) / initial_balance) * 100
        self.assertAlmostEqual(metrics["return_pct"], expected_return, places=3)

    def test_pips_calculation(self):
        """Test pips calculation"""
        positions = self._create_sample_positions()
        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        self.assertIn("total_pips", metrics)
        self.assertIn("avg_pips", metrics)

        # Avg pips should equal total pips / total trades
        if metrics["total_trades"] > 0:
            expected_avg = metrics["total_pips"] / metrics["total_trades"]
            self.assertAlmostEqual(metrics["avg_pips"], expected_avg, places=3)

    def test_edge_score_calculation(self):
        """Test edge score calculation (win_rate * 2 - 1)"""
        positions = []

        # Create 6 wins and 4 losses (60% win rate)
        for i in range(6):
            pos = Position(entry_index=i*10, entry_price=1.1000, stop_loss=1.0950, take_profit=1.1100, lot_size=0.01)
            pos.close(exit_index=i*10+5, exit_price=1.1100, exit_reason="take_profit")
            positions.append(pos)

        for i in range(4):
            pos = Position(entry_index=60+i*10, entry_price=1.1100, stop_loss=1.1050, take_profit=1.1200, lot_size=0.01)
            pos.close(exit_index=60+i*10+5, exit_price=1.1050, exit_reason="stop_loss")
            positions.append(pos)

        metrics = PerformanceMetrics.calculate_metrics(positions, initial_balance=10000)

        # Edge score = win_rate * 2 - 1
        expected_edge = metrics["win_rate"] * 2 - 1
        self.assertAlmostEqual(metrics["edge_score"], expected_edge, places=3)

    def test_metrics_with_single_position(self):
        """Test metrics calculation with a single position"""
        pos = Position(entry_index=0, entry_price=1.1000, stop_loss=1.0950, take_profit=1.1100, lot_size=0.01)
        pos.close(exit_index=5, exit_price=1.1100, exit_reason="take_profit")

        metrics = PerformanceMetrics.calculate_metrics([pos], initial_balance=10000)

        self.assertEqual(metrics["total_trades"], 1)
        self.assertEqual(metrics["wins"], 1)
        self.assertEqual(metrics["losses"], 0)
        self.assertEqual(metrics["win_rate"], 1.0)
        self.assertEqual(metrics["avg_hold_time"], 5)
        self.assertEqual(metrics["max_hold_time"], 5)

    def test_max_consecutive_helper(self):
        """Test _max_consecutive helper method"""
        positions = []

        # Create pattern: W, W, L, W, L, L, W, W, W
        outcomes = [True, True, False, True, False, False, True, True, True]

        for i, is_win in enumerate(outcomes):
            pos = Position(entry_index=i*10, entry_price=1.1000, stop_loss=1.0950, take_profit=1.1100, lot_size=0.01)
            if is_win:
                pos.close(exit_index=i*10+5, exit_price=1.1100, exit_reason="take_profit")
            else:
                pos.close(exit_index=i*10+5, exit_price=1.0950, exit_reason="stop_loss")
            positions.append(pos)

        max_wins = PerformanceMetrics._max_consecutive(positions, True)
        max_losses = PerformanceMetrics._max_consecutive(positions, False)

        self.assertEqual(max_wins, 3)  # Last 3 wins
        self.assertEqual(max_losses, 2)  # Two consecutive losses in middle

    def _create_sample_positions(self):
        """Helper method to create sample positions for testing"""
        positions = []

        # Winning position
        pos1 = Position(entry_index=0, entry_price=1.1000, stop_loss=1.0950, take_profit=1.1100, lot_size=0.01)
        pos1.close_partial(exit_index=5, exit_price=1.1080, percent=0.5)
        pos1.close(exit_index=10, exit_price=1.1150, exit_reason="take_profit")
        positions.append(pos1)

        # Losing position
        pos2 = Position(entry_index=15, entry_price=1.1050, stop_loss=1.1000, take_profit=1.1150, lot_size=0.01)
        pos2.close_partial(exit_index=18, exit_price=1.1020, percent=0.5)
        pos2.close(exit_index=20, exit_price=1.0980, exit_reason="stop_loss")
        positions.append(pos2)

        # Another winning position
        pos3 = Position(entry_index=25, entry_price=1.0950, stop_loss=1.0900, take_profit=1.1050, lot_size=0.01)
        pos3.close_partial(exit_index=30, exit_price=1.1030, percent=0.5)
        pos3.close(exit_index=35, exit_price=1.1080, exit_reason="take_profit")
        positions.append(pos3)

        return positions


if __name__ == '__main__':
    unittest.main()
