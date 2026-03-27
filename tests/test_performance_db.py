import unittest
import sqlite3
import os
import json
from datetime import datetime, date
from DiscoveryEngine.database.performance_db import StrategyPerformanceDB

class TestStrategyPerformanceDB(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_performance.sqlite"
        self.db = StrategyPerformanceDB(self.db_path)
        self.db.connect()
        # Set row_factory and recreate cursor for dict-style access
        self.db.conn.row_factory = sqlite3.Row
        self.test_cursor = self.db.conn.cursor()

    def tearDown(self):
        self.db.disconnect()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_record_daily_snapshot(self):
        """Test recording a daily performance snapshot"""
        snapshot = {
            "strategy_id": 1,
            "strategy_name": "Test Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "snapshot_date": "2024-01-15",
            "total_trades": 50,
            "winning_trades": 30,
            "losing_trades": 20,
            "win_rate": 60.0,
            "average_win": 100.0,
            "average_loss": -50.0,
            "profit_factor": 3.0,
            "expectancy": 10.0,
            "edge_score": 85.0,
            "sharpe_ratio": 1.5,
            "max_drawdown": -500.0,
            "max_drawdown_pct": -5.0,
            "total_pnl": 2000.0
        }

        snapshot_id = self.db.record_daily_snapshot(snapshot)
        self.assertIsNotNone(snapshot_id)

        # Verify snapshot was inserted correctly
        self.test_cursor.execute("SELECT * FROM strategy_snapshots WHERE id = ?", (snapshot_id,))
        row = self.test_cursor.fetchone()

        self.assertEqual(row["strategy_id"], 1)
        self.assertEqual(row["strategy_name"], "Test Strategy")
        self.assertEqual(row["symbol"], "EURUSD")
        self.assertEqual(row["timeframe"], "H1")
        self.assertEqual(row["snapshot_date"], "2024-01-15")
        self.assertEqual(row["total_trades"], 50)
        self.assertEqual(row["winning_trades"], 30)
        self.assertEqual(row["win_rate"], 60.0)
        self.assertEqual(row["profit_factor"], 3.0)

    def test_record_daily_snapshot_with_date_object(self):
        """Test recording snapshot with date object"""
        snapshot = {
            "strategy_id": 2,
            "strategy_name": "Date Test Strategy",
            "symbol": "GBPUSD",
            "timeframe": "H4",
            "snapshot_date": date(2024, 2, 20),
            "total_trades": 25,
            "win_rate": 55.0
        }

        snapshot_id = self.db.record_daily_snapshot(snapshot)
        self.assertIsNotNone(snapshot_id)

        # Verify date was converted correctly
        self.test_cursor.execute("SELECT snapshot_date FROM strategy_snapshots WHERE id = ?", (snapshot_id,))
        row = self.test_cursor.fetchone()
        self.assertEqual(row["snapshot_date"], "2024-02-20")

    def test_record_backtest(self):
        """Test recording a backtest result"""
        backtest = {
            "strategy_id": 1,
            "strategy_name": "Backtest Strategy",
            "symbol": "USDJPY",
            "timeframe": "D1",
            "backtest_date": "2024-01-10",
            "backtest_config": {
                "trail_mult": 1.0,
                "sl_atr_mult": 1.5
            },
            "total_trades": 100,
            "winning_trades": 65,
            "losing_trades": 35,
            "win_rate": 65.0,
            "average_win": 120.0,
            "average_loss": -60.0,
            "profit_factor": 3.7,
            "expectancy": 25.0,
            "edge_score": 90.0,
            "sharpe_ratio": 2.1,
            "max_drawdown": -800.0,
            "max_drawdown_pct": -8.0,
            "max_consecutive_wins": 10,
            "max_consecutive_losses": 5,
            "total_pnl": 5000.0,
            "is_isomorphic": True,
            "is_os_verified": True,
            "monte_carlo_pass": True
        }

        backtest_id = self.db.record_backtest(backtest)
        self.assertIsNotNone(backtest_id)

        # Verify backtest was inserted correctly
        self.test_cursor.execute("SELECT * FROM backtest_results WHERE id = ?", (backtest_id,))
        row = self.test_cursor.fetchone()

        self.assertEqual(row["strategy_id"], 1)
        self.assertEqual(row["strategy_name"], "Backtest Strategy")
        self.assertEqual(row["symbol"], "USDJPY")
        self.assertEqual(row["timeframe"], "D1")
        self.assertEqual(row["backtest_date"], "2024-01-10")
        self.assertEqual(row["total_trades"], 100)
        self.assertEqual(row["win_rate"], 65.0)
        self.assertEqual(row["max_consecutive_wins"], 10)

        # Verify boolean fields
        self.assertEqual(row["is_isomorphic"], 1)
        self.assertEqual(row["is_os_verified"], 1)
        self.assertEqual(row["monte_carlo_pass"], 1)

        # Verify backtest_config was JSON serialized
        config = json.loads(row["backtest_config"])
        self.assertEqual(config["trail_mult"], 1.0)
        self.assertEqual(config["sl_atr_mult"], 1.5)

    def test_record_backtest_without_config(self):
        """Test recording backtest without config"""
        backtest = {
            "strategy_id": 3,
            "strategy_name": "Simple Backtest",
            "symbol": "XAUUSD",
            "timeframe": "H1",
            "backtest_date": "2024-03-01",
            "total_trades": 75,
            "win_rate": 58.0
        }

        backtest_id = self.db.record_backtest(backtest)
        self.assertIsNotNone(backtest_id)

        # Verify backtest_config is None
        self.test_cursor.execute("SELECT backtest_config FROM backtest_results WHERE id = ?", (backtest_id,))
        row = self.test_cursor.fetchone()
        self.assertIsNone(row["backtest_config"])

    def test_get_historical_performance_snapshots(self):
        """Test retrieving historical snapshots"""
        from datetime import datetime, timedelta
        current_date = datetime.now()
        date1 = (current_date - timedelta(days=55)).strftime('%Y-%m-%d')
        date2 = (current_date - timedelta(days=40)).strftime('%Y-%m-%d')
        date3 = (current_date - timedelta(days=25)).strftime('%Y-%m-%d')

        # Insert multiple snapshots with recent dates
        snapshots = [
            {
                "strategy_id": 1,
                "strategy_name": "Test Strategy",
                "symbol": "EURUSD",
                "timeframe": "H1",
                "snapshot_date": date1,
                "total_trades": 10,
                "win_rate": 50.0
            },
            {
                "strategy_id": 1,
                "strategy_name": "Test Strategy",
                "symbol": "EURUSD",
                "timeframe": "H1",
                "snapshot_date": date2,
                "total_trades": 20,
                "win_rate": 60.0
            },
            {
                "strategy_id": 1,
                "strategy_name": "Test Strategy",
                "symbol": "EURUSD",
                "timeframe": "H1",
                "snapshot_date": date3,
                "total_trades": 30,
                "win_rate": 55.0
            }
        ]

        for snapshot in snapshots:
            self.db.record_daily_snapshot(snapshot)

        # Get all snapshots for strategy 1
        results = self.db.get_historical_performance(
            strategy_id=1,
            days=90,
            data_type="snapshots"
        )

        self.assertEqual(len(results), 3)
        # Results should be ordered by date DESC
        self.assertEqual(results[0]["snapshot_date"], date3)
        self.assertEqual(results[1]["snapshot_date"], date2)
        self.assertEqual(results[2]["snapshot_date"], date1)

    def test_get_historical_performance_backtests(self):
        """Test retrieving historical backtests"""
        from datetime import datetime, timedelta
        current_date = datetime.now()

        # Create dates within the last 60 days
        date1 = (current_date - timedelta(days=40)).strftime('%Y-%m-%d')
        date2 = (current_date - timedelta(days=10)).strftime('%Y-%m-%d')

        # Insert multiple backtests with recent dates
        backtests = [
            {
                "strategy_id": 2,
                "strategy_name": "Backtest Strategy",
                "symbol": "GBPUSD",
                "timeframe": "H4",
                "backtest_date": date1,
                "backtest_config": {"param": 1},
                "total_trades": 100,
                "win_rate": 60.0
            },
            {
                "strategy_id": 2,
                "strategy_name": "Backtest Strategy",
                "symbol": "GBPUSD",
                "timeframe": "H4",
                "backtest_date": date2,
                "backtest_config": {"param": 2},
                "total_trades": 150,
                "win_rate": 62.0
            }
        ]

        for backtest in backtests:
            self.db.record_backtest(backtest)

        # Get all backtests for strategy 2
        results = self.db.get_historical_performance(
            strategy_id=2,
            days=60,
            data_type="backtests"
        )

        self.assertEqual(len(results), 2)
        # Verify backtest_config was deserialized
        self.assertIsInstance(results[0]["backtest_config"], dict)
        self.assertEqual(results[0]["backtest_config"]["param"], 2)
        self.assertEqual(results[1]["backtest_config"]["param"], 1)

    def test_get_historical_performance_all_strategies(self):
        """Test retrieving historical data for all strategies"""
        from datetime import datetime, timedelta
        current_date = datetime.now()
        test_date = (current_date - timedelta(days=10)).strftime('%Y-%m-%d')

        # Insert snapshots for multiple strategies with recent dates
        snapshot1 = {
            "strategy_id": 1,
            "strategy_name": "Strategy 1",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "snapshot_date": test_date,
            "total_trades": 10,
            "win_rate": 50.0
        }

        snapshot2 = {
            "strategy_id": 2,
            "strategy_name": "Strategy 2",
            "symbol": "GBPUSD",
            "timeframe": "H4",
            "snapshot_date": test_date,
            "total_trades": 20,
            "win_rate": 60.0
        }

        self.db.record_daily_snapshot(snapshot1)
        self.db.record_daily_snapshot(snapshot2)

        # Get all snapshots (no strategy_id filter)
        results = self.db.get_historical_performance(
            strategy_id=None,
            days=30,
            data_type="snapshots"
        )

        self.assertEqual(len(results), 2)

    def test_compare_live_vs_backtest(self):
        """Test comparing live vs backtest performance"""
        # Insert live snapshot
        snapshot = {
            "strategy_id": 1,
            "strategy_name": "Test Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "snapshot_date": "2024-02-01",
            "total_trades": 50,
            "winning_trades": 30,
            "losing_trades": 20,
            "win_rate": 60.0,
            "profit_factor": 2.5,
            "expectancy": 15.0,
            "sharpe_ratio": 1.8,
            "max_drawdown_pct": -4.0,
            "total_pnl": 1500.0
        }
        self.db.record_daily_snapshot(snapshot)

        # Insert backtest result
        backtest = {
            "strategy_id": 1,
            "strategy_name": "Test Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "backtest_date": "2024-01-15",
            "total_trades": 100,
            "winning_trades": 55,
            "losing_trades": 45,
            "win_rate": 55.0,
            "profit_factor": 2.0,
            "expectancy": 12.0,
            "sharpe_ratio": 1.5,
            "max_drawdown_pct": -5.0,
            "total_pnl": 3000.0,
            "is_isomorphic": True,
            "is_os_verified": True,
            "monte_carlo_pass": True
        }
        self.db.record_backtest(backtest)

        # Compare
        comparison = self.db.compare_live_vs_backtest(strategy_id=1)

        self.assertIsNotNone(comparison)
        self.assertEqual(comparison["strategy_id"], 1)
        self.assertEqual(comparison["strategy_name"], "Test Strategy")

        # Check live metrics
        self.assertEqual(comparison["live"]["total_trades"], 50)
        self.assertEqual(comparison["live"]["win_rate"], 60.0)

        # Check backtest metrics
        self.assertEqual(comparison["backtest"]["total_trades"], 100)
        self.assertEqual(comparison["backtest"]["win_rate"], 55.0)

        # Check comparison metrics
        self.assertEqual(comparison["comparison"]["win_rate_diff"], 5.0)
        self.assertEqual(comparison["comparison"]["profit_factor_diff"], 0.5)
        self.assertEqual(comparison["comparison"]["is_underperforming"], False)
        self.assertAlmostEqual(comparison["comparison"]["performance_ratio"], 60.0/55.0, places=2)

        # Check analysis
        self.assertIn("OUTPERFORMING", comparison["analysis"])

    def test_compare_live_vs_backtest_underperforming(self):
        """Test comparison when live is underperforming"""
        # Insert live snapshot with lower performance
        snapshot = {
            "strategy_id": 2,
            "strategy_name": "Underperforming Strategy",
            "symbol": "GBPUSD",
            "timeframe": "H4",
            "snapshot_date": "2024-02-01",
            "total_trades": 30,
            "winning_trades": 12,
            "losing_trades": 18,
            "win_rate": 40.0,
            "profit_factor": 1.2,
            "expectancy": 5.0
        }
        self.db.record_daily_snapshot(snapshot)

        # Insert backtest with higher performance
        backtest = {
            "strategy_id": 2,
            "strategy_name": "Underperforming Strategy",
            "symbol": "GBPUSD",
            "timeframe": "H4",
            "backtest_date": "2024-01-15",
            "total_trades": 100,
            "winning_trades": 60,
            "losing_trades": 40,
            "win_rate": 60.0,
            "profit_factor": 2.0,
            "expectancy": 15.0
        }
        self.db.record_backtest(backtest)

        # Compare
        comparison = self.db.compare_live_vs_backtest(strategy_id=2)

        self.assertIsNotNone(comparison)
        self.assertEqual(comparison["comparison"]["win_rate_diff"], -20.0)
        self.assertEqual(comparison["comparison"]["is_underperforming"], True)
        self.assertIn("UNDERPERFORMING", comparison["analysis"])

    def test_compare_live_vs_backtest_missing_data(self):
        """Test comparison with missing data returns None"""
        # No data inserted
        comparison = self.db.compare_live_vs_backtest(strategy_id=999)
        self.assertIsNone(comparison)

        # Only live data, no backtest
        snapshot = {
            "strategy_id": 3,
            "strategy_name": "No Backtest Strategy",
            "symbol": "USDJPY",
            "timeframe": "D1",
            "snapshot_date": "2024-02-01",
            "total_trades": 10,
            "win_rate": 50.0
        }
        self.db.record_daily_snapshot(snapshot)

        comparison = self.db.compare_live_vs_backtest(strategy_id=3)
        self.assertIsNone(comparison)

    def test_detect_degradation_no_degradation(self):
        """Test degradation detection when performance is stable"""
        # Insert multiple snapshots with stable performance
        base_snapshot = {
            "strategy_id": 1,
            "strategy_name": "Stable Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "total_trades": 50,
            "winning_trades": 30,
            "losing_trades": 20,
            "win_rate": 60.0,
            "sharpe_ratio": 2.0,
            "total_pnl": 1000.0
        }

        dates = ["2025-12-01", "2025-12-15", "2026-01-01", "2026-01-15", "2026-02-01",
                 "2026-02-15", "2026-02-20", "2026-02-21", "2026-02-22", "2026-02-23",
                 "2026-02-24", "2026-02-25"]

        for date in dates:
            snapshot = base_snapshot.copy()
            snapshot["snapshot_date"] = date
            self.db.record_daily_snapshot(snapshot)

        # Detect degradation
        result = self.db.detect_degradation(strategy_id=1, lookback_days=180, rolling_window=5)

        self.assertIsNotNone(result)
        self.assertEqual(result["strategy_id"], 1)
        self.assertFalse(result["degradation_detected"])
        self.assertIn("No significant degradation detected", result["alerts"][0])

    def test_detect_degradation_sharpe_decline(self):
        """Test degradation detection when Sharpe ratio declines"""
        # Insert snapshots with declining Sharpe ratio
        dates = ["2025-12-01", "2025-12-15", "2026-01-01", "2026-01-15", "2026-02-01",
                 "2026-02-15", "2026-02-20", "2026-02-21", "2026-02-22", "2026-02-23",
                 "2026-02-24", "2026-02-25"]

        sharpe_values = [3.0, 2.8, 2.5, 2.2, 2.0, 1.8, 1.5, 1.2, 1.0, 0.8, 0.5, 0.3]

        for i, date in enumerate(dates):
            snapshot = {
                "strategy_id": 2,
                "strategy_name": "Declining Strategy",
                "symbol": "GBPUSD",
                "timeframe": "H4",
                "snapshot_date": date,
                "total_trades": 50,
                "win_rate": 60.0,
                "sharpe_ratio": sharpe_values[i],
                "total_pnl": 1000.0
            }
            self.db.record_daily_snapshot(snapshot)

        # Detect degradation
        result = self.db.detect_degradation(
            strategy_id=2,
            lookback_days=180,
            rolling_window=5,
            sharpe_threshold=0.5
        )

        self.assertIsNotNone(result)
        self.assertTrue(result["degradation_detected"])
        self.assertLess(result["metrics"]["sharpe_ratio_change"], 0)
        self.assertTrue(any("Sharpe ratio declined" in alert for alert in result["alerts"]))

    def test_detect_degradation_winrate_decline(self):
        """Test degradation detection when win rate declines"""
        # Insert snapshots with declining win rate
        dates = ["2025-12-01", "2025-12-15", "2026-01-01", "2026-01-15", "2026-02-01",
                 "2026-02-15", "2026-02-20", "2026-02-21", "2026-02-22", "2026-02-23",
                 "2026-02-24", "2026-02-25"]

        winrate_values = [65.0, 63.0, 60.0, 58.0, 55.0, 52.0, 50.0, 48.0, 45.0, 42.0, 40.0, 38.0]

        for i, date in enumerate(dates):
            snapshot = {
                "strategy_id": 3,
                "strategy_name": "Winrate Decline Strategy",
                "symbol": "USDJPY",
                "timeframe": "D1",
                "snapshot_date": date,
                "total_trades": 50,
                "winning_trades": int(50 * winrate_values[i] / 100),
                "losing_trades": int(50 * (100 - winrate_values[i]) / 100),
                "win_rate": winrate_values[i],
                "sharpe_ratio": 2.0,
                "total_pnl": 1000.0
            }
            self.db.record_daily_snapshot(snapshot)

        # Detect degradation
        result = self.db.detect_degradation(
            strategy_id=3,
            lookback_days=180,
            rolling_window=5,
            winrate_threshold=5.0
        )

        self.assertIsNotNone(result)
        self.assertTrue(result["degradation_detected"])
        self.assertLess(result["metrics"]["win_rate_change"], 0)
        self.assertTrue(any("Win rate declined" in alert for alert in result["alerts"]))

    def test_detect_degradation_insufficient_data(self):
        """Test degradation detection with insufficient data"""
        # Only insert a few snapshots with recent dates
        dates = ["2026-02-20", "2026-02-21", "2026-02-22"]
        for i, date in enumerate(dates):
            snapshot = {
                "strategy_id": 4,
                "strategy_name": "Low Data Strategy",
                "symbol": "XAUUSD",
                "timeframe": "H1",
                "snapshot_date": date,
                "total_trades": 10,
                "win_rate": 50.0,
                "sharpe_ratio": 1.5,
                "total_pnl": 100.0
            }
            self.db.record_daily_snapshot(snapshot)

        # Detect degradation - should return None due to insufficient data
        result = self.db.detect_degradation(strategy_id=4, lookback_days=90, rolling_window=30)
        self.assertIsNone(result)

    def test_snapshot_replace_existing(self):
        """Test that inserting a snapshot with same strategy_id and date replaces it"""
        snapshot1 = {
            "strategy_id": 5,
            "strategy_name": "Update Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "snapshot_date": "2024-01-15",
            "total_trades": 10,
            "win_rate": 50.0
        }

        snapshot2 = {
            "strategy_id": 5,
            "strategy_name": "Update Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "snapshot_date": "2024-01-15",
            "total_trades": 20,  # Updated value
            "win_rate": 60.0     # Updated value
        }

        id1 = self.db.record_daily_snapshot(snapshot1)
        id2 = self.db.record_daily_snapshot(snapshot2)

        # Both should succeed (second replaces first)
        self.assertIsNotNone(id1)
        self.assertIsNotNone(id2)

        # Verify only one record exists with updated values
        self.test_cursor.execute(
            "SELECT * FROM strategy_snapshots WHERE strategy_id = 5 AND snapshot_date = '2024-01-15'"
        )
        rows = self.test_cursor.fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["total_trades"], 20)
        self.assertEqual(rows[0]["win_rate"], 60.0)

    def test_backtest_replace_existing(self):
        """Test that inserting a backtest with same strategy_id and date replaces it"""
        backtest1 = {
            "strategy_id": 6,
            "strategy_name": "Update Backtest",
            "symbol": "GBPUSD",
            "timeframe": "H4",
            "backtest_date": "2024-01-15",
            "total_trades": 100,
            "win_rate": 55.0
        }

        backtest2 = {
            "strategy_id": 6,
            "strategy_name": "Update Backtest",
            "symbol": "GBPUSD",
            "timeframe": "H4",
            "backtest_date": "2024-01-15",
            "total_trades": 150,  # Updated value
            "win_rate": 60.0      # Updated value
        }

        id1 = self.db.record_backtest(backtest1)
        id2 = self.db.record_backtest(backtest2)

        # Both should succeed (second replaces first)
        self.assertIsNotNone(id1)
        self.assertIsNotNone(id2)

        # Verify only one record exists with updated values
        self.test_cursor.execute(
            "SELECT * FROM backtest_results WHERE strategy_id = 6 AND backtest_date = '2024-01-15'"
        )
        rows = self.test_cursor.fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["total_trades"], 150)
        self.assertEqual(rows[0]["win_rate"], 60.0)

if __name__ == '__main__':
    unittest.main()
