import unittest
from unittest.mock import MagicMock
import sys
import os

# MetaTrader5 is already mocked globally in tests/conftest.py
if 'MetaTrader5' not in sys.modules:
    sys.modules['MetaTrader5'] = MagicMock()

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

class TestSocketInjection(unittest.TestCase):
    def setUp(self):
        self.client = SocketClient()
        self.client.sock = MagicMock()
        # Mock connect to always return True so we don't try actual connection
        self.client.connect = MagicMock(return_value=True)

    def test_injection_prevention(self):
        """
        Verifies that the client raises ValueError when injection is attempted.
        """
        symbol = "EURUSD"
        indicator_name = "RSI|INJECTED_COMMAND"
        params = [14]

        with self.assertRaises(ValueError) as cm:
            self.client.get_custom_buffer(symbol, 60, indicator_name, 0, 100, params)

        self.assertIn("Invalid characters", str(cm.exception))

        # Verify that nothing was sent
        self.client.sock.sendall.assert_not_called()

    def test_param_injection_prevention(self):
        """
        Verifies that injection via params is also prevented.
        """
        symbol = "EURUSD"
        indicator_name = "RSI"
        params = ["14|DROP_TABLE"]

        with self.assertRaises(ValueError):
            self.client.get_custom_buffer(symbol, 60, indicator_name, 0, 100, params)

    def test_valid_input(self):
        """
        Verifies that valid input works as expected.
        """
        symbol = "EURUSD"
        indicator_name = "RSI"
        params = [14]

        self.client.get_custom_buffer(symbol, 60, indicator_name, 0, 100, params)

        args, _ = self.client.sock.sendall.call_args
        sent_data = args[0]

        expected = b"GET_CUSTOM|EURUSD|60|RSI|0|100|14"
        self.assertEqual(sent_data, expected)

if __name__ == '__main__':
    unittest.main()
