import sys
import unittest
from unittest.mock import MagicMock, patch
import json
import os
from datetime import datetime, date

# MetaTrader5 is already mocked globally in tests/conftest.py
if 'MetaTrader5' not in sys.modules:
    sys.modules['MetaTrader5'] = MagicMock()

# Adjust path to import live.compliance_manager
sys.path.append(os.getcwd())
from live.compliance_manager import ComplianceManager

class TestComplianceManager(unittest.TestCase):
    def setUp(self):
        self.test_state_file = "live/compliance_state_test.json"
        # Ensure clean state
        if os.path.exists(self.test_state_file):
            os.remove(self.test_state_file)

        # Start patching mt5 in the module under test
        self.mt5_patcher = patch('live.compliance_manager.mt5')
        self.mock_mt5 = self.mt5_patcher.start()

        # Configure the mock account
        self.mock_account = MagicMock()
        self.mock_account.balance = 100000.0
        self.mock_account.equity = 100000.0
        self.mock_mt5.account_info.return_value = self.mock_account

    def tearDown(self):
        self.mt5_patcher.stop()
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
            with patch('live.compliance_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value.date.return_value = date(2025, 1, 2)

                # Balance increased overnight
                self.mock_account.balance = 101000.0
                cm.check_safety()

                self.assertEqual(cm.day_start_balance, 101000.0)

    def test_emergency_shutdown_closes_positions(self):
        """Test that emergency shutdown calls close_all_positions on execution bridge."""
        state = {"initial_balance": 100000.0}
        with open(self.test_state_file, 'w') as f:
            json.dump(state, f)

        mock_bridge = MagicMock()

        with patch('live.compliance_manager.STATE_FILE', self.test_state_file):
            cm = ComplianceManager(max_account_drawdown_pct=0.10, execution_bridge=mock_bridge)

            # Equity drops to 89k (11k loss > 10k allowed)
            self.mock_account.equity = 89000.0
            self.mock_account.balance = 89000.0

            result = cm.check_safety()

            self.assertFalse(result)
            mock_bridge.close_all_positions.assert_called_once()

if __name__ == '__main__':
    unittest.main()
