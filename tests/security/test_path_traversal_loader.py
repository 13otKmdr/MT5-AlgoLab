
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
from DiscoveryEngine.bridge.historical_data_loader import HistoricalDataLoader

class TestHistoricalDataLoaderSecurity(unittest.TestCase):
    def setUp(self):
        self.loader = HistoricalDataLoader("data/historical")

    def test_symbol_traversal_validation(self):
        """Test that symbols containing path traversal characters are rejected"""
        unsafe_symbols = [
            "../secret",
            "..\\secret",
            "/etc/passwd",
            "C:\\Windows\\System32"
        ]

        for symbol in unsafe_symbols:
            with self.subTest(symbol=symbol):
                # We expect a ValueError or similar when trying to load unsafe paths
                # Currently it does NOT raise, so this test will fail until we implement the fix
                with self.assertRaises(ValueError, msg=f"Should raise ValueError for symbol: {symbol}"):
                    self.loader.load_csv(symbol, "H1")

    def test_timeframe_traversal_validation(self):
        """Test that timeframes containing path traversal characters are rejected"""
        unsafe_timeframes = [
            "../H1",
            "H1/../../"
        ]

        for tf in unsafe_timeframes:
            with self.subTest(timeframe=tf):
                with self.assertRaises(ValueError, msg=f"Should raise ValueError for timeframe: {tf}"):
                    self.loader.load_csv("EURUSD", tf)

if __name__ == '__main__':
    unittest.main()
