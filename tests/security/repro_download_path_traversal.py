
import sys
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add execution directory to path
sys.path.insert(0, os.path.abspath("execution"))

# Mock yfinance
sys.modules["yfinance"] = MagicMock()

import download_historical_data

def setup_mocks():
    mock_yf = sys.modules["yfinance"]
    mock_data = MagicMock()
    mock_data.empty = False

    # Make sure chaining works and returns the same mock object
    mock_data.rename.return_value = mock_data
    mock_data.reset_index.return_value = mock_data
    mock_data.resample.return_value.agg.return_value.dropna.return_value.reset_index.return_value = mock_data
    mock_data.dropna.return_value = mock_data

    # Handle slicing: data[['col']] returns mock_data
    mock_data.__getitem__.return_value = mock_data

    # Handle min/max for logging
    mock_data.min.return_value = "2020-01-01"
    mock_data.max.return_value = "2020-01-02"

    mock_data.columns = ['Open', 'High', 'Low', 'Close', 'Volume']

    # Spy on to_csv
    mock_data.to_csv = MagicMock()

    mock_yf.download.return_value = mock_data
    return mock_data

def test_path_traversal():
    print("Testing Path Traversal in download_historical_data.py...")

    output_dir = Path("data/historical")

    # Test 1: Malicious Timeframe
    print("\nTest 1: Malicious Timeframe")
    mock_data = setup_mocks()
    symbol = "EURUSD"
    timeframe = "../../.tmp/pwned"

    try:
        download_historical_data.download_symbol(symbol, timeframe, 1, output_dir)
        print("FAILURE: ValueError not raised for timeframe.")
    except ValueError as e:
        print(f"Caught expected ValueError: {e}")
        if "Invalid characters" in str(e) or "Path traversal" in str(e):
             print("SUCCESS: Timeframe path traversal was blocked.")

    # Test 2: Malicious Symbol
    print("\nTest 2: Malicious Symbol")
    mock_data = setup_mocks()
    symbol = "../pwned"
    timeframe = "H1"

    try:
        download_historical_data.download_symbol(symbol, timeframe, 1, output_dir)
        print("FAILURE: ValueError not raised for symbol.")
    except ValueError as e:
        print(f"Caught expected ValueError: {e}")
        if "Invalid characters" in str(e) or "Path traversal" in str(e):
             print("SUCCESS: Symbol path traversal was blocked.")

if __name__ == "__main__":
    test_path_traversal()
