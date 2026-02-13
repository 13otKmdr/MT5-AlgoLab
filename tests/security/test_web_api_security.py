
import sys
import unittest
from pathlib import Path
from typing import Optional
from pydantic import ValidationError

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from web.api.discovery import LaunchDiscoveryRequest

class TestWebApiSecurity(unittest.TestCase):
    def test_category_validation(self):
        """Test that category must be in VALID_CATEGORIES"""
        # Valid category
        req = LaunchDiscoveryRequest(category="crypto", timeframe="H1")
        self.assertEqual(req.category, "crypto")

        # Invalid category
        with self.assertRaises(ValidationError) as cm:
            LaunchDiscoveryRequest(category="invalid_cat", timeframe="H1")
        self.assertIn("Invalid category", str(cm.exception))

        # Test optional (None)
        req = LaunchDiscoveryRequest(timeframe="H1")
        self.assertIsNone(req.category)

    def test_symbol_validation_traversal(self):
        """Test that symbol validation rejects path traversal"""
        # Valid symbol
        req = LaunchDiscoveryRequest(symbol="BTCUSD", timeframe="H1")
        self.assertEqual(req.symbol, "BTCUSD")

        # Path traversal
        with self.assertRaises(ValidationError) as cm:
            LaunchDiscoveryRequest(symbol="../../etc/passwd", timeframe="H1")
        self.assertIn("Invalid symbol format", str(cm.exception))

    def test_symbol_validation_injection(self):
        """Test that symbol validation rejects command injection attempts"""
        # Command injection (starts with -)
        with self.assertRaises(ValidationError) as cm:
            LaunchDiscoveryRequest(symbol="--help", timeframe="H1")
        self.assertIn("Invalid symbol format", str(cm.exception))

        # Semicolon injection (if somehow passed to shell)
        with self.assertRaises(ValidationError) as cm:
            LaunchDiscoveryRequest(symbol="BTC;rm -rf", timeframe="H1")
        self.assertIn("Invalid symbol format", str(cm.exception))

    def test_symbol_validation_valid_formats(self):
        """Test valid symbol formats"""
        valid_symbols = [
            "EURUSD",
            "BTCUSD.sim",
            "US500_H1",
            "Symbol.With.Dots",
            "Symbol-With-Dash"
        ]
        for sym in valid_symbols:
            req = LaunchDiscoveryRequest(symbol=sym, timeframe="H1")
            self.assertEqual(req.symbol, sym)

if __name__ == '__main__':
    unittest.main()
