import sys
from unittest.mock import MagicMock

# Mock dependencies before import
sys.modules['pandas'] = MagicMock()
sys.modules['numpy'] = MagicMock()
sys.modules['MetaTrader5'] = MagicMock()

import unittest
from DiscoveryEngine.bridge.historical_data_loader import HistoricalDataLoader

class TestHistoricalDataLoaderSecurity(unittest.TestCase):
    def setUp(self):
        # We don't need to actually load data, just test validation
        # The constructor calls Path(data_dir).mkdir(), which is fine
        self.loader = HistoricalDataLoader("data/historical")

    def test_symbol_traversal_validation(self):
        """Test that symbols containing path traversal characters are rejected"""
        unsafe_symbols = [
            "..",
            "../secret",
            "..\\secret",
            "/etc/passwd",
            "C:\\Windows\\System32"
        ]

        for symbol in unsafe_symbols:
            with self.subTest(symbol=symbol):
                # The _validate_filename_input method is what we want to test
                # It raises ValueError if invalid
                with self.assertRaises(ValueError, msg=f"Should raise ValueError for symbol: {symbol}"):
                    self.loader._validate_filename_input(symbol, "symbol")

    def test_timeframe_traversal_validation(self):
        """Test that timeframes containing path traversal characters are rejected"""
        unsafe_timeframes = [
            "../H1",
            "H1/../../"
        ]

        for tf in unsafe_timeframes:
            with self.subTest(timeframe=tf):
                with self.assertRaises(ValueError, msg=f"Should raise ValueError for timeframe: {tf}"):
                    self.loader._validate_filename_input(tf, "timeframe")

if __name__ == '__main__':
    unittest.main()
