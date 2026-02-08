import unittest
from pydantic import ValidationError
from web.api.discovery import LaunchDiscoveryRequest

class TestApiValidation(unittest.TestCase):
    def test_valid_symbol(self):
        req = LaunchDiscoveryRequest(symbol="EURUSD", timeframe="H1")
        self.assertEqual(req.symbol, "EURUSD")

    def test_invalid_symbol(self):
        invalid_symbols = [
            "EURUSD; rm -rf /",
            "../../etc/passwd",
            "Symbol with spaces",
            "Symbol/With/Slash",
            "Symbol\\With\\Backslash",
            "Symbol|Pipe"
        ]
        for sym in invalid_symbols:
            with self.assertRaises(ValidationError, msg=f"Should reject {sym}"):
                LaunchDiscoveryRequest(symbol=sym, timeframe="H1")

    def test_valid_category(self):
        req = LaunchDiscoveryRequest(category="crypto", timeframe="H1")
        self.assertEqual(req.category, "crypto")

    def test_invalid_category(self):
        invalid_categories = [
            "invalid_category",
            "crypto; rm -rf /",
            "../../etc/passwd"
        ]
        for cat in invalid_categories:
            with self.assertRaises(ValidationError, msg=f"Should reject {cat}"):
                LaunchDiscoveryRequest(category=cat, timeframe="H1")

if __name__ == '__main__':
    unittest.main()
