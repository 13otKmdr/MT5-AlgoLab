import unittest
from unittest.mock import MagicMock
import sys
import os

# Mock MetaTrader5 and numpy before importing anything else
sys.modules['MetaTrader5'] = MagicMock()
sys.modules['numpy'] = MagicMock()

# Determine paths
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '../..'))
discovery_engine_path = os.path.join(project_root, 'DiscoveryEngine')

# Add paths
if project_root not in sys.path:
    sys.path.insert(0, project_root)
if discovery_engine_path not in sys.path:
    sys.path.insert(0, discovery_engine_path)

from DiscoveryEngine.bridge.socket_client import SocketClient

class TestPathTraversal(unittest.TestCase):
    def setUp(self):
        self.client = SocketClient()
        self.client.sock = MagicMock()
        # Mock connect to always return True
        self.client.connect = MagicMock(return_value=True)

    def test_path_traversal_prevention(self):
        """
        Verifies that the client raises ValueError when path traversal is attempted in indicator_name.
        """
        symbol = "EURUSD"
        params = [14]

        # Test cases for path traversal
        malicious_inputs = [
            "../secret",
            "folder/../secret",
            "..\\windows",
            "/etc/passwd",
            "C:\\Windows\\System32"
        ]

        for bad_input in malicious_inputs:
            with self.subTest(input=bad_input):
                with self.assertRaises(ValueError) as cm:
                    self.client.get_custom_buffer(symbol, 60, bad_input, 0, 100, params)

                # Check that the error message relates to path traversal
                # Note: Exact message will be defined in implementation
                # Ideally "Path traversal" or "Invalid characters"
                self.assertTrue("Path traversal" in str(cm.exception) or "Invalid characters" in str(cm.exception))

        # Verify that nothing was sent
        self.client.sock.sendall.assert_not_called()

    def test_valid_indicator_name(self):
        """
        Verifies that valid indicator names are allowed.
        """
        valid_names = ["RSI", "MyIndicator", "Super_Trend_V1"]
        for name in valid_names:
            with self.subTest(name=name):
                try:
                    self.client.get_custom_buffer("EURUSD", 60, name, 0, 100, [14])
                except ValueError:
                    self.fail(f"Valid indicator name '{name}' raised ValueError")

if __name__ == '__main__':
    unittest.main()
