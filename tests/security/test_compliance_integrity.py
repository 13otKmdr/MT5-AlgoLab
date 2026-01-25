import sys
import unittest
from unittest.mock import MagicMock, patch
import json
import os
import tempfile
import shutil

# Mock MetaTrader5
sys.modules['MetaTrader5'] = MagicMock()
import MetaTrader5 as mt5

# Adjust path
sys.path.append(os.getcwd())
from live.compliance_manager import ComplianceManager

class TestComplianceIntegrity(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.state_file = os.path.join(self.test_dir, "compliance_state.json")

        # Mock account info
        self.mock_account = MagicMock()
        self.mock_account.balance = 100000.0
        self.mock_account.equity = 100000.0
        mt5.account_info.return_value = self.mock_account

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_save_and_load_integrity(self):
        """Test basic save and load works"""
        with patch('live.compliance_manager.STATE_FILE', self.state_file):
            cm = ComplianceManager()
            cm.check_safety() # Initializes and saves

            self.assertTrue(os.path.exists(self.state_file))
            with open(self.state_file, 'r') as f:
                data = json.load(f)
                self.assertEqual(data['initial_balance'], 100000.0)

            # Create new instance, should load existing
            cm2 = ComplianceManager()
            self.assertEqual(cm2.initial_balance, 100000.0)

    def test_corrupted_state_resets_balance(self):
        """Demonstrate vulnerability: Corrupted file causes reset of initial balance"""
        # Create corrupted file
        with open(self.state_file, 'w') as f:
            f.write("{ invalid json") # Corrupted

        with patch('live.compliance_manager.STATE_FILE', self.state_file):
            cm = ComplianceManager()
            # __init__ calls _load_state, which catches exception and logs error, leaving initial_balance as None
            self.assertIsNone(cm.initial_balance)

            # Now simulate account balance dropped to 90k
            self.mock_account.balance = 90000.0

            # check_safety sees None, and re-initializes to CURRENT balance (90k)
            cm.check_safety()

            self.assertEqual(cm.initial_balance, 90000.0)
            # The 10k loss is forgotten.

    def test_atomic_write_simulation(self):
        """
        Verify that we can write to the file.
        (We'll manually inspect code for atomicity, but this checks functional correctness)
        """
        with patch('live.compliance_manager.STATE_FILE', self.state_file):
            cm = ComplianceManager()
            cm.check_safety()

            # Modify internal state and save
            cm.initial_balance = 105000.0
            cm._save_state()

            with open(self.state_file, 'r') as f:
                data = json.load(f)
                self.assertEqual(data['initial_balance'], 105000.0)

if __name__ == '__main__':
    unittest.main()
