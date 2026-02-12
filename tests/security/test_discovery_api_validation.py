import unittest
from pydantic import ValidationError
from web.api.discovery import LaunchDiscoveryRequest

class TestDiscoveryAPIValidation(unittest.TestCase):

    def test_valid_category(self):
        """Test valid category is accepted"""
        req = LaunchDiscoveryRequest(category="crypto", timeframe="H1")
        self.assertEqual(req.category, "crypto")

    def test_valid_symbol(self):
        """Test valid symbol is accepted"""
        req = LaunchDiscoveryRequest(symbol="EURUSD.sim", timeframe="H1")
        self.assertEqual(req.symbol, "EURUSD.sim")

    def test_invalid_category_path_traversal(self):
        """Test path traversal in category is rejected"""
        with self.assertRaises(ValidationError):
            LaunchDiscoveryRequest(category="../evil", timeframe="H1")

    def test_invalid_category_choice(self):
        """Test invalid category choice is rejected"""
        with self.assertRaises(ValidationError):
            LaunchDiscoveryRequest(category="invalid_cat", timeframe="H1")

    def test_invalid_symbol_path_traversal(self):
        """Test path traversal in symbol is rejected"""
        with self.assertRaises(ValidationError):
            LaunchDiscoveryRequest(symbol="../../etc/passwd", timeframe="H1")

    def test_invalid_symbol_chars(self):
        """Test invalid characters in symbol are rejected"""
        with self.assertRaises(ValidationError):
            LaunchDiscoveryRequest(symbol="EURUSD; rm -rf /", timeframe="H1")

    def test_symbol_regex(self):
        """Test strict symbol regex"""
        # Should allow alphanumeric, dot, underscore, hyphen
        req = LaunchDiscoveryRequest(symbol="BTC_USD-PERP.P", timeframe="H1")
        self.assertEqual(req.symbol, "BTC_USD-PERP.P")

        # Should reject spaces
        with self.assertRaises(ValidationError):
            LaunchDiscoveryRequest(symbol="EUR USD", timeframe="H1")

        # Should reject special chars
        with self.assertRaises(ValidationError):
            LaunchDiscoveryRequest(symbol="EURUSD$", timeframe="H1")

if __name__ == '__main__':
    unittest.main()
