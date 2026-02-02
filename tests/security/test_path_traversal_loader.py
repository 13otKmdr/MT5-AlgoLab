"""
Security Test for HistoricalDataLoader
Verifies path traversal protections
"""
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
import sys

# Mock pandas before importing HistoricalDataLoader
with patch.dict(sys.modules, {'pandas': MagicMock(), 'numpy': MagicMock()}):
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
        # Currently this might NOT raise ValueError, but our goal is to make it raise one.
        # So we assert that it raises ValueError.
        # If the code is not fixed yet, this test will FAIL.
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

    # We just want to ensure validation passes.
    # The subsequent file not found or parse error is fine/expected since we don't have real files.
    # We mock _find_csv_file to return None so it exits cleanly after validation

    with patch.object(loader, '_find_csv_file', return_value=None):
        loader.load_csv("EURUSD", "H1")
        loader.load_csv("BTCF26.sim", "H1") # Dots in symbol name (extension) should be allowed?
        # Wait, if we block dots, we might block extensions.
        # The previous socket client blocked ".." but allowed ".".
