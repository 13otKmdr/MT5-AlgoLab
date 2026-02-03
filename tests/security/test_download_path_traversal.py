import sys
import pytest
from unittest.mock import MagicMock, patch

# Mock yfinance before importing the module to avoid ImportError or network calls
sys.modules["yfinance"] = MagicMock()

# Import the module under test
from execution import download_historical_data

class TestDownloadPathTraversal:
    """Security tests for path traversal in download_historical_data.py"""

    def test_path_traversal_timeframe(self, tmp_path):
        """Verify that path traversal characters in timeframe are rejected."""
        symbol = "EURUSD"
        # Attempt to traverse up directories
        timeframe = "../../.tmp/pwned"
        output_dir = tmp_path

        with pytest.raises(ValueError, match="Invalid characters"):
            download_historical_data.download_symbol(symbol, timeframe, 1, output_dir)

    def test_path_traversal_symbol(self, tmp_path):
        """Verify that path traversal characters in symbol are rejected."""
        # Attempt to traverse up directories
        symbol = "../pwned"
        timeframe = "H1"
        output_dir = tmp_path

        with pytest.raises(ValueError, match="Invalid characters"):
            download_historical_data.download_symbol(symbol, timeframe, 1, output_dir)

    def test_valid_input(self, tmp_path):
        """Verify that valid inputs are accepted (mocking the actual download)."""
        symbol = "EURUSD"
        timeframe = "H1"
        output_dir = tmp_path

        # Setup mocks for the download process
        mock_yf = sys.modules["yfinance"]
        mock_data = MagicMock()
        mock_data.empty = False

        # Mock chaining methods
        mock_data.rename.return_value = mock_data
        mock_data.reset_index.return_value = mock_data
        mock_data.resample.return_value.agg.return_value.dropna.return_value.reset_index.return_value = mock_data
        mock_data.dropna.return_value = mock_data
        mock_data.__getitem__.return_value = mock_data

        mock_yf.download.return_value = mock_data

        # Should not raise exception
        result = download_historical_data.download_symbol(symbol, timeframe, 1, output_dir)

        # Result depends on mock behavior, but we just check it doesn't crash
        assert result is True or result is False
