import sys
from unittest.mock import MagicMock
import os
import unittest
import logging

# Ensure DiscoveryEngine root is in path so we can import 'database' if needed
# But wait, main.py expects 'bridge' to be importable.
# If we run this file, we want to mock things.

# MetaTrader5 is already mocked globally in tests/conftest.py
if 'MetaTrader5' not in sys.modules:
    sys.modules['MetaTrader5'] = MagicMock()

# Determine project root
current_dir = os.path.dirname(os.path.abspath(__file__))
# DiscoveryEngine/logic/ -> DiscoveryEngine/ -> root
project_root = os.path.dirname(os.path.dirname(current_dir))
discovery_engine_root = os.path.join(project_root, 'DiscoveryEngine')

if discovery_engine_root not in sys.path:
    sys.path.insert(0, discovery_engine_root)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Now imports
try:
    from database.results_db import ResultsDatabase
except ImportError:
    try:
        from DiscoveryEngine.database.results_db import ResultsDatabase
    except ImportError:
        # Last resort: add DiscoveryEngine/database to path? No.
        # Maybe imports in main.py are the issue.
        # But results_db doesn't import main.
        # However, if we import DiscoveryEngine.database.results_db, and it works, great.
        raise

class TestResultsDatabaseSecurity(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_results_db_sec.sqlite"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.db = ResultsDatabase(self.db_path)
        self.db.connect()
        # Suppress logging during tests
        logging.getLogger('database.results_db').setLevel(logging.CRITICAL)

    def tearDown(self):
        self.db.disconnect()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_get_top_strategies_whitelist(self):
        # Insert dummy data with DIFFERENT unique keys
        self.db.cursor.execute("INSERT INTO strategies (strategy_name, symbol, timeframe, trigger_indicator, trigger_parameters, confirmation_indicator, confirmation_parameters, created_at, updated_at, total_trades, edge_score, win_rate) VALUES ('test1', 'EURUSD', 'H1', 'A', '[]', 'B', '[]', '2023-01-01', '2023-01-01', 100, 1.0, 60.0)")
        self.db.cursor.execute("INSERT INTO strategies (strategy_name, symbol, timeframe, trigger_indicator, trigger_parameters, confirmation_indicator, confirmation_parameters, created_at, updated_at, total_trades, edge_score, win_rate) VALUES ('test2', 'EURUSD', 'H1', 'A', '[]', 'C', '[]', '2023-01-01', '2023-01-01', 100, 2.0, 70.0)")
        self.db.conn.commit()

        # Test valid sort
        results = self.db.get_top_strategies(limit=10, order_by="win_rate")
        self.assertEqual(results[0]['strategy_name'], 'test2') # 70.0 > 60.0

        # Test invalid sort (should fallback to edge_score)
        # edge_score: test2 (2.0) > test1 (1.0)
        results = self.db.get_top_strategies(limit=10, order_by="invalid_col")
        self.assertEqual(results[0]['strategy_name'], 'test2')

    def test_sql_injection_attempt(self):
        # Insert dummy data
        self.db.cursor.execute("INSERT INTO strategies (strategy_name, symbol, timeframe, trigger_indicator, trigger_parameters, confirmation_indicator, confirmation_parameters, created_at, updated_at, total_trades, edge_score) VALUES ('test1', 'EURUSD', 'H1', 'A', '[]', 'B', '[]', '2023-01-01', '2023-01-01', 100, 1.0)")
        self.db.conn.commit()

        # Attempt injection
        results = self.db.get_top_strategies(limit=1, order_by="edge_score; DROP TABLE strategies; --")

        # Check that table still exists
        self.db.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='strategies'")
        self.assertTrue(self.db.cursor.fetchone())

        # Check result is valid
        self.assertEqual(len(results), 1)

if __name__ == '__main__':
    unittest.main()
