import unittest
import sqlite3
import os
import json
from DiscoveryEngine.database.results_db import ResultsDatabase

class TestResultsDatabase(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_results.sqlite"
        self.db = ResultsDatabase(self.db_path)
        self.db.connect()
        self.db.conn.row_factory = sqlite3.Row

    def tearDown(self):
        self.db.disconnect()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_save_strategy_and_trades(self):
        trades = [
            {
                "entry_idx": 10,
                "exit_idx": 15,
                "entry_price": 1.1000,
                "exit_price": 1.1010,
                "pnl": 10.0,
                "is_win": True,
                "exit_reason": "tp"
            },
            {
                "entry_idx": 20,
                "exit_idx": 25,
                "entry_price": 1.1020,
                "exit_price": 1.1010,
                "pnl": -10.0,
                "is_win": False,
                "exit_reason": "sl"
            }
        ]

        strategy_config = {
            "name": "Test Strategy",
            "trigger_indicator": "RSI",
            "trigger_parameters": {"period": 14},
            "confirmation_indicator": "MACD",
            "confirmation_parameters": {"fast": 12, "slow": 26, "signal": 9}
        }

        performance = {
            "total_trades": 2,
            "winning_trades": 1,
            "losing_trades": 1,
            "win_rate": 0.5,
            "total_pnl": 0.0
        }

        strategy_id = self.db.save_strategy(strategy_config, performance, trades)
        self.assertIsNotNone(strategy_id)

        # Verify trades were inserted correctly
        self.db.cursor.execute("SELECT * FROM trades WHERE strategy_id = ?", (strategy_id,))
        rows = self.db.cursor.fetchall()
        self.assertEqual(len(rows), 2)

        # Check first trade (index 0 is id, 1 is strategy_id, ...)
        # id, strategy_id, entry_idx, exit_idx, entry_price, exit_price, pnl, is_win, exit_reason

        # Row 0 -> First trade
        self.assertEqual(rows[0][2], 10) # entry_idx
        self.assertEqual(rows[0][5], 1.1010) # exit_price
        self.assertEqual(rows[0][7], 1) # is_win (True -> 1)
        self.assertEqual(rows[0][8], "tp") # exit_reason

        # Row 1 -> Second trade
        self.assertEqual(rows[1][2], 20)
        self.assertEqual(rows[1][7], 0) # is_win (False -> 0)

if __name__ == '__main__':
    unittest.main()
