
import unittest
import sys
from unittest.mock import MagicMock

# Mock dependencies before import
sys.modules['numpy'] = MagicMock()

# Import the class under test
# We need to ensure we can import even if DiscoveryEngine is not in path
import os
sys.path.append(os.getcwd())

try:
    from DiscoveryEngine.bridge.socket_client import SocketClient
except ImportError:
    # If run directly from tests dir
    sys.path.append(os.path.join(os.getcwd(), '../..'))
    from DiscoveryEngine.bridge.socket_client import SocketClient

class TestSocketPathTraversal(unittest.TestCase):
    def setUp(self):
        self.client = SocketClient()

    def test_path_traversal_indicators_blocked(self):
        """Test that indicator names with path traversal characters are blocked"""
        suspicious_names = [
            "../secret",
            "..\\secret",
            "/etc/passwd",
            "C:\\Windows\\System32\\calc.exe",
            "normal/../../traversal",
            "indicator..name" # Suspicious double dot
        ]

        for name in suspicious_names:
            with self.subTest(name=name):
                with self.assertRaises(ValueError, msg=f"Should block {name}"):
                    self.client._validate_input(name, "indicator_name")

    def test_valid_indicators_allowed(self):
        """Test that valid indicator names are allowed"""
        valid_names = [
            "RSI",
            "MACD",
            "MyCustomIndicator",
            "Indicator_123",
            "Momentum"
        ]

        for name in valid_names:
            with self.subTest(name=name):
                try:
                    self.client._validate_input(name, "indicator_name")
                except ValueError as e:
                    self.fail(f"Should allow {name} but raised {e}")

    def test_symbol_validation_stricter(self):
        """Test that symbols also respect the stricter validation"""
        # Symbols shouldn't have slashes or dots usually, but definitely not ..
        suspicious_symbols = [
            "EUR/USD", # If we block slash, this might be blocked.
                       # Standard MT5 symbols are EURUSD.
                       # If user uses "EUR/USD", it will now fail.
            "../EURUSD"
        ]

        # We assume standard MT5 symbols for now.
        # If "EUR/USD" is required, we might need different validation for symbols.
        # But given config uses "EURUSD", blocking "/" is safe.

        for symbol in suspicious_symbols:
             with self.subTest(symbol=symbol):
                with self.assertRaises(ValueError, msg=f"Should block {symbol}"):
                    self.client._validate_input(symbol, "symbol")

if __name__ == '__main__':
    unittest.main()
