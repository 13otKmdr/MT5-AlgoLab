import unittest
from unittest.mock import MagicMock
import sys
import os

# Mock MetaTrader5 and numpy before importing anything else
sys.modules['MetaTrader5'] = MagicMock()
sys.modules['numpy'] = MagicMock()
sys.modules['pandas'] = MagicMock()

# Determine paths
current_dir = os.path.dirname(os.path.abspath(__file__))
# tests/security -> tests -> root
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
        self.client.connect = MagicMock(return_value=True)

    def test_path_traversal_prevention(self):
        """
        Verifies that the client raises ValueError when path traversal is attempted.
        """
        symbol = "EURUSD"
        # Attempt to access a file outside the indicators directory
        indicator_name = "../../../Secrets"
        params = [14]

        with self.assertRaises(ValueError) as cm:
            self.client.get_custom_buffer(symbol, 60, indicator_name, 0, 100, params)

        self.assertIn("Invalid characters", str(cm.exception))

    def test_absolute_path_prevention(self):
        """
        Verifies that absolute paths (starting with / or C:\\) are blocked.
        """
        symbol = "EURUSD"
        indicator_name = "/etc/passwd"
        params = [14]

        with self.assertRaises(ValueError):
            self.client.get_custom_buffer(symbol, 60, indicator_name, 0, 100, params)

    def test_backslash_prevention(self):
        """
        Verifies that backslashes (Windows paths) are blocked.
        """
        symbol = "EURUSD"
        indicator_name = "..\\Secrets"
        params = [14]

        with self.assertRaises(ValueError):
            self.client.get_custom_buffer(symbol, 60, indicator_name, 0, 100, params)

if __name__ == '__main__':
    unittest.main()
