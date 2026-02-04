import sys
from unittest.mock import MagicMock, patch
import pandas as pd
from pathlib import Path

# Mock yfinance before importing the module
sys.modules["yfinance"] = MagicMock()

# Import the module under test
# Note: execution folder is in root
from execution.download_historical_data import download_symbol

def test_path_traversal():
    print("Testing Path Traversal in download_historical_data.py...")

    # Setup mock data
    mock_df = pd.DataFrame({
        'Open': [1.0], 'High': [2.0], 'Low': [0.5], 'Close': [1.5], 'Volume': [100],
        'Datetime': [pd.Timestamp("2023-01-01")]
    })

    # Configure yfinance mock
    # yfinance.download returns a DataFrame
    sys.modules["yfinance"].download.return_value = mock_df

    # We need to mock to_csv to verify the path
    with patch("pandas.DataFrame.to_csv") as mock_to_csv:
        # malicious symbol
        symbol = "../evil"
        output_dir = Path("data/test")

        # Call function
        try:
            download_symbol(symbol, "H1", 1, output_dir)
        except ValueError as e:
            print(f"Caught expected ValueError: {e}")
            if "Invalid characters" in str(e) or "Path traversal" in str(e):
                print("SECURITY CHECK PASSED: Path traversal was blocked.")
                return

        # Verify to_csv was called
        if mock_to_csv.call_count > 0:
            args, _ = mock_to_csv.call_args
            path_arg = str(args[0])
            print(f"Write path: {path_arg}")
            if ".." in path_arg and "evil" in path_arg:
                print("VULNERABILITY CONFIRMED: Path traversal detected in output path.")
            else:
                print(f"Path seems safe: {path_arg}")
        else:
            print("to_csv not called.")

if __name__ == "__main__":
    test_path_traversal()
