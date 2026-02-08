
import unittest
from unittest.mock import MagicMock, patch
import sys
from pydantic import ValidationError

# Mock dependencies to avoid import errors
sys.modules['web.services.discovery_runner'] = MagicMock()
sys.modules['web.services.progress_monitor'] = MagicMock()

# Now import the module under test
from web.api.discovery import LaunchDiscoveryRequest

class TestLaunchDiscoveryRequestValidation(unittest.TestCase):
    def test_valid_category(self):
        """Test that valid categories are accepted"""
        valid_categories = ['test', 'crypto', 'commodities', 'indices',
                           'spot_fx_tier1', 'spot_fx_tier2', 'spot_fx_tier3', 'spot_fx_tier4']
        for category in valid_categories:
            req = LaunchDiscoveryRequest(category=category, timeframe="H1")
            self.assertEqual(req.category, category)

    def test_invalid_category(self):
        """Test that invalid categories are rejected"""
        invalid_categories = ['invalid', 'sql_injection', 'rm -rf /']
        for category in invalid_categories:
            with self.assertRaises(ValidationError):
                LaunchDiscoveryRequest(category=category, timeframe="H1")

    def test_valid_symbol(self):
        """Test that valid symbols are accepted"""
        valid_symbols = ['EURUSD', 'BTCF26.sim', 'US500H26', 'Symbol_With_Underscore', 'Symbol-With-Hyphen']
        for symbol in valid_symbols:
            req = LaunchDiscoveryRequest(symbol=symbol, timeframe="H1")
            self.assertEqual(req.symbol, symbol)

    def test_invalid_symbol(self):
        """Test that invalid symbols (potential injection) are rejected"""
        invalid_symbols = [
            '../../etc/passwd',  # Path traversal
            'EURUSD; rm -rf /',  # Command injection
            'Symbol/With/Slash', # Path separator
            'Symbol:With:Colon', # Potential command separator
            'Symbol&With&Ampersand', # Command chaining
            ' '                  # Empty space
        ]
        for symbol in invalid_symbols:
            with self.assertRaises(ValidationError):
                LaunchDiscoveryRequest(symbol=symbol, timeframe="H1")

    def test_timeframe_basic_validation(self):
        """Verify timeframe is required/defaults correctly"""
        # Timeframe has a default "H1"
        req = LaunchDiscoveryRequest(category="crypto")
        self.assertEqual(req.timeframe, "H1")

        # Explicit timeframe
        req = LaunchDiscoveryRequest(category="crypto", timeframe="H4")
        self.assertEqual(req.timeframe, "H4")

if __name__ == '__main__':
    unittest.main()
