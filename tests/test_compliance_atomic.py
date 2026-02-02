import sys
import unittest
from unittest.mock import MagicMock, patch
import json
import os
import glob

# MetaTrader5 is already mocked globally in tests/conftest.py
# If running this test individually without pytest, ensure we handle the import.
if 'MetaTrader5' not in sys.modules:
    sys.modules['MetaTrader5'] = MagicMock()

import MetaTrader5 as mt5

# Adjust path to import live.compliance_manager
sys.path.append(os.getcwd())
from live.compliance_manager import ComplianceManager

class TestComplianceAtomic(unittest.TestCase):
    def setUp(self):
        self.test_dir = "live"
        self.test_state_file = os.path.join(self.test_dir, "compliance_state_atomic_test.json")
        # Ensure clean state
        if os.path.exists(self.test_state_file):
            os.remove(self.test_state_file)

        # Clean up any leftover tmp files
        for f in glob.glob(os.path.join(self.test_dir, "*.tmp")):
            try:
                os.remove(f)
            except:
                pass

        # Mock MT5 account info
        self.mock_account = MagicMock()
        self.mock_account.balance = 100000.0
        self.mock_account.equity = 100000.0
        mt5.account_info.return_value = self.mock_account

    def tearDown(self):
        if os.path.exists(self.test_state_file):
            os.remove(self.test_state_file)
        # Clean up any leftover tmp files
        for f in glob.glob(os.path.join(self.test_dir, "*.tmp")):
            try:
                os.remove(f)
            except:
                pass

    def test_save_state_creates_file(self):
        with patch('live.compliance_manager.STATE_FILE', self.test_state_file):
            cm = ComplianceManager()
            # Trigger save via check_safety (initialization)
            cm.check_safety()

            self.assertTrue(os.path.exists(self.test_state_file))
            with open(self.test_state_file, 'r') as f:
                data = json.load(f)
                self.assertEqual(data['initial_balance'], 100000.0)

    def test_save_state_atomic_behavior(self):
        """
        Verify that we can write multiple times and the file is updated.
        We can't easily test the 'atomic' part without race conditions,
        but we can ensure the logic flow works.
        """
        with patch('live.compliance_manager.STATE_FILE', self.test_state_file):
            cm = ComplianceManager()
            cm.initial_balance = 50000.0
            cm._save_state()

            with open(self.test_state_file, 'r') as f:
                data = json.load(f)
                self.assertEqual(data['initial_balance'], 50000.0)

            # Check for leftover tmp files
            tmp_files = glob.glob(os.path.join(self.test_dir, "*.tmp"))
            self.assertEqual(len(tmp_files), 0, f"Found leftover temp files: {tmp_files}")

if __name__ == '__main__':
    unittest.main()
