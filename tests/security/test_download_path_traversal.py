import sys
import os
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path

# Add project root to path to ensure imports work
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Mock yfinance before importing the module under test
# This prevents network calls or import errors if yfinance isn't installed
sys.modules["yfinance"] = MagicMock()

from execution.download_historical_data import download_symbol

def test_download_symbol_path_traversal():
    """
    Verify that download_symbol raises ValueError when a path traversal attempt
    is made via the symbol argument.
    """
    # Setup mock data for yfinance download result
    # We need a DataFrame-like object even though we expect it to fail before use
    # but strictly speaking validation happens first.

    # We patch pandas inside the function scope or module scope if needed,
    # but here validation happens before yf.download call.

    malicious_inputs = [
        "../evil",
        "../../etc/passwd",
        "evil/../good",
        "test\0bad",
        "invalid/char"
    ]

    output_dir = Path("data/test_output")

    for malicious_symbol in malicious_inputs:
        with pytest.raises(ValueError, match="Invalid characters"):
            download_symbol(malicious_symbol, "H1", 1, output_dir)

def test_download_timeframe_path_traversal():
    """
    Verify that download_symbol raises ValueError when a path traversal attempt
    is made via the timeframe argument.
    """
    output_dir = Path("data/test_output")

    with pytest.raises(ValueError, match="Invalid characters"):
        download_symbol("EURUSD", "../H1", 1, output_dir)

def test_valid_input_passes_validation():
    """
    Verify that valid inputs do NOT raise ValueError during validation.
    (We mock the rest of the function to avoid actual download)
    """
    output_dir = Path("data/test_output")

    # We mock get_yf_ticker and logger to avoid side effects and errors
    with patch("execution.download_historical_data.get_yf_ticker") as mock_ticker, \
         patch("execution.download_historical_data.logger") as mock_logger, \
         patch("execution.download_historical_data.yf.download") as mock_download:

        # Configure mock to return empty dataframe so it returns False early
        # after validation passes
        mock_download.return_value.empty = True

        # Should not raise ValueError
        download_symbol("EURUSD", "H1", 1, output_dir)
        download_symbol("BTCUSD", "D1", 1, output_dir)
