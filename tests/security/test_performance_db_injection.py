import unittest
import sqlite3
import os
from unittest.mock import patch, MagicMock
from DiscoveryEngine.database.performance_db import StrategyPerformanceDB

class TestPerformanceDbSqlInjection(unittest.TestCase):
    """Test SQL injection prevention in StrategyPerformanceDB"""

    def setUp(self):
        """Set up an in-memory test database"""
        self.db_path = ":memory:"
        self.db = StrategyPerformanceDB(db_path=self.db_path)
        self.db.connect()
        self.test_cursor = self.db.conn.cursor()

    def tearDown(self):
        """Clean up test database"""
        self.db.disconnect()

    def test_get_historical_performance_sql_injection(self):
        """Test that get_historical_performance is safe from SQL injection via days parameter"""

        # Insert a test snapshot
        snapshot = {
            "strategy_id": 1,
            "strategy_name": "Test Strategy",
            "symbol": "EURUSD",
            "timeframe": "H1",
            "snapshot_date": "2024-01-01",
            "total_trades": 10,
            "win_rate": 50.0
        }
        self.db.record_daily_snapshot(snapshot)

        # Attempt SQL injection using the days parameter
        # In the original vulnerable code, this string was interpolated directly: f"-{days} days"
        # We try to inject a quote and some additional SQL to see if it modifies the query logic
        malicious_days = "30 days') OR 1=1 --"

        try:
            # If parameterized, this will either return empty list or fail cleanly without executing injected SQL
            results = self.db.get_historical_performance(strategy_id=1, days=malicious_days)

            # Verify the injected SQL wasn't executed as SQL structure
            # If 1=1 was evaluated, it might bypass the date restriction, but since the snapshot date
            # is 2024, it won't be returned by a safe query anyway unless the DB date logic is tricked.

            # Since the database uses date('now', ?) and ? gets bound as "-30 days') OR 1=1 -- days",
            # SQLite date() function simply evaluates this malformed modifier to NULL.
            # date('now', NULL) is NULL. So the condition date(...) >= NULL is false.
            self.assertEqual(len(results), 0)

        except sqlite3.OperationalError as e:
            # If the query had been executed via f-string, it might throw an error or succeed depending on syntax.
            # E.g. date('now', '-30 days') OR 1=1 -- days') would have mismatched parenthesis.
            # With parameterization, we shouldn't get syntax errors related to our payload.
            self.fail(f"OperationalError raised, parameterization might be missing: {e}")

if __name__ == '__main__':
    unittest.main()
