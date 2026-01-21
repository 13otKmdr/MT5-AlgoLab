import sys
import unittest
from unittest.mock import MagicMock, patch
import json
import os
from datetime import datetime, date

# Mock MetaTrader5 before importing the module under test
sys.modules['MetaTrader5'] = MagicMock()
import MetaTrader5 as mt5

# Adjust path to import live.compliance_manager
sys.path.append(os.getcwd())
from live.compliance_manager import ComplianceManager

class TestComplianceManager(unittest.TestCase):
    def setUp(self):
        self.test_state_file = "live/compliance_state_test.json"
        # Ensure clean state
        if os.path.exists(self.test_state_file):
            os.remove(self.test_state_file)

        # Mock MT5 account info
        self.mock_account = MagicMock()
        self.mock_account.balance = 100000.0
        self.mock_account.equity = 100000.0
        mt5.account_info.return_value = self.mock_account

        # We need to patch the file path in the class or instance to point to our test file
        # Since I haven't implemented the class yet, I'll assume I can pass it or patch a class attribute.
        # For now, I will subclass or patch the method that defines the filename if hardcoded.
        # Better: I will implement the class to allow overriding the filename or just use a patch context.

    def tearDown(self):
        if os.path.exists(self.test_state_file):
            os.remove(self.test_state_file)

    def test_initialization_creates_state(self):
        """Test that a new manager creates a state file with current balance as initial balance."""
        with patch('live.compliance_manager.STATE_FILE', self.test_state_file):
            cm = ComplianceManager(max_account_drawdown_pct=0.10) # 10% max drawdown

            # Trigger check_safety to initialize state
            result = cm.check_safety()

            self.assertTrue(result)
            self.assertTrue(os.path.exists(self.test_state_file))

            with open(self.test_state_file, 'r') as f:
                state = json.load(f)
                self.assertEqual(state['initial_balance'], 100000.0)

    def test_load_existing_state(self):
        """Test that manager loads existing initial balance."""
        # Create existing state
        state = {"initial_balance": 100000.0}
        with open(self.test_state_file, 'w') as f:
            json.dump(state, f)

        with patch('live.compliance_manager.STATE_FILE', self.test_state_file):
            cm = ComplianceManager(max_account_drawdown_pct=0.10)

            # Change actual account balance to simulate trading (equity drop)
            self.mock_account.balance = 95000.0
            self.mock_account.equity = 95000.0

            result = cm.check_safety()

            self.assertTrue(result)
            # Should NOT update initial_balance in file
            with open(self.test_state_file, 'r') as f:
                new_state = json.load(f)
                self.assertEqual(new_state['initial_balance'], 100000.0)

    def test_max_drawdown_breach(self):
        """Test that check_safety returns False when drawdown limit is breached."""
        # Initial 100k. Max drawdown 10% (10k). Breach level 90k.
        state = {"initial_balance": 100000.0}
        with open(self.test_state_file, 'w') as f:
            json.dump(state, f)

        with patch('live.compliance_manager.STATE_FILE', self.test_state_file):
            cm = ComplianceManager(max_account_drawdown_pct=0.10)

            # Equity drops to 89k (11k loss > 10k allowed)
            self.mock_account.equity = 89000.0
            self.mock_account.balance = 89000.0

            result = cm.check_safety()

            self.assertFalse(result)
            # Verify emergency shutdown called (mocked implicitly? No, need to check side effects or logs)
            # but return False is key.

    def test_daily_loss_reset(self):
        """Test that day_start_balance updates on new day."""
        with patch('live.compliance_manager.STATE_FILE', self.test_state_file):
            cm = ComplianceManager()

            # Day 1
            self.mock_account.balance = 100000.0
            cm.check_safety()
            self.assertEqual(cm.day_start_balance, 100000.0)

            # Day 2
            # We need to simulate a date change.
            # Since check_safety uses datetime.now(), we can patch datetime
            with patch('live.compliance_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value.date.return_value = date(2025, 1, 2)

                # Balance increased overnight
                self.mock_account.balance = 101000.0
                cm.check_safety()

                self.assertEqual(cm.day_start_balance, 101000.0)

if __name__ == '__main__':
    unittest.main()
