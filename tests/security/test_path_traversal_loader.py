"""
Security Test for HistoricalDataLoader
Verifies path traversal protections
"""
import pytest
from unittest.mock import patch
from DiscoveryEngine.bridge.historical_data_loader import HistoricalDataLoader

def test_path_traversal_symbol_blocked():
    """Test that symbols with path traversal characters are blocked"""
    loader = HistoricalDataLoader("data/test")

    suspicious_symbols = [
        "../secret",
        "..\\secret",
        "/etc/passwd",
        "C:\\Windows\\System32\\calc.exe",
        "normal/../../traversal"
    ]

    for symbol in suspicious_symbols:
        with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
            loader.load_csv(symbol, "H1")

def test_path_traversal_timeframe_blocked():
    """Test that timeframes with path traversal characters are blocked"""
    loader = HistoricalDataLoader("data/test")

    with pytest.raises(ValueError, match="Invalid characters|Path traversal"):
        loader.load_csv("EURUSD", "../H1")

def test_valid_inputs_allowed():
    """Test that normal inputs are allowed (mocking file existence/parsing to avoid other errors)"""
    loader = HistoricalDataLoader("data/test")

    # We mock _find_csv_file to return None so it exits cleanly after validation
    # This ensures we don't try to actually read files (which don't exist)
    with patch.object(loader, '_find_csv_file', return_value=None):
        loader.load_csv("EURUSD", "H1")
        # Dots in symbol name (extension or broker suffix) should be allowed,
        # as long as they are not ".."
        loader.load_csv("BTCF26.sim", "H1")
