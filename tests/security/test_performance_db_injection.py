import unittest
import os
import sys

# Add parent directory to sys.path
sys.path.append(os.getcwd())

from DiscoveryEngine.database.performance_db import StrategyPerformanceDB

class TestPerformanceDbSqlInjection(unittest.TestCase):
    def setUp(self):
        # Create an in-memory DB for testing
        self.db = StrategyPerformanceDB(db_path=":memory:")
        self.db.connect()

        # Insert a dummy snapshot to ensure queries work
        self.db.cursor.execute(
            """INSERT INTO strategy_snapshots
            (strategy_id, strategy_name, symbol, timeframe, snapshot_date, total_trades, winning_trades, losing_trades, win_rate, average_win, average_loss, profit_factor, expectancy, edge_score, sharpe_ratio, max_drawdown, max_drawdown_pct, total_pnl, created_at)
            VALUES (?, ?, 'EURUSD', 'H1', date('now'), 0, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, '2023-01-01')""",
            (1, 'Safe Strategy')
        )
        self.db.conn.commit()

    def tearDown(self):
        self.db.disconnect()

    def test_get_historical_performance_sql_injection_days(self):
        """
        Test that SQL injection via the 'days' parameter is prevented.
        """
        # A payload that would execute a UNION SELECT if injected into the date modifier directly:
        # AND date(snapshot_date) >= date('now', '-30 days') UNION SELECT 'a', 'b' -- days')
        malicious_days = "30 days') UNION SELECT 999, 999, 'injected', 'injected', 'injected', 'injected', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'injected' --"

        try:
            results = self.db.get_historical_performance(strategy_id=1, days=malicious_days, data_type="snapshots")

            # Since it's parameterized, SQLite will treat it as a literal date modifier
            # It will fail to parse that as a valid date modifier, and return NULL for the date() call.
            # Thus, the WHERE clause won't match, or it will just safely execute.
            # We must ensure that our DB wasn't manipulated and that we don't see 'injected' strings.

            # Check that none of the results contain the injected string in the strategy_name column or anywhere else
            for res in results:
                self.assertNotIn('injected', list(res.values()), "SQL injection succeeded!")

        except Exception as e:
            self.fail(f"Query failed, possibly due to SQL injection vulnerability or poor parameterization: {e}")

if __name__ == '__main__':
    unittest.main()
