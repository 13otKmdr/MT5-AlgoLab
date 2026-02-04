import sys
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
import pandas as pd

# Mock yfinance before importing the module under test
sys.modules["yfinance"] = MagicMock()

# Import the function to test
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from execution.download_historical_data import download_symbol

class TestDownloadPathTraversal(unittest.TestCase):
    def test_path_traversal(self):
        """
        Test that a path traversal in 'symbol' argument is rejected.
        """
        # Setup mock data for yfinance download result
        real_df = pd.DataFrame({
            'Open': [1.0], 'High': [2.0], 'Low': [0.5], 'Close': [1.5], 'Volume': [100],
            'Datetime': [pd.Timestamp("2023-01-01")]
        })
        sys.modules["yfinance"].download.return_value = real_df

        with patch("pandas.DataFrame.to_csv") as mock_to_csv:
            symbol = "../evil"
            timeframe = "H1"
            output_dir = Path("data/test")

            print(f"\nTesting malicious symbol: {symbol}")

            # Should return False due to validation error
            result = download_symbol(symbol, timeframe, 1, output_dir)

            if not result:
                print("SUCCESS: Function returned False (rejected input).")
            else:
                print("FAILURE: Function returned True.")

            if mock_to_csv.called:
                print("FAILURE: to_csv was called!")
            else:
                print("SUCCESS: to_csv was NOT called.")

    def test_valid_input(self):
        """
        Test that valid input still works.
        """
        real_df = pd.DataFrame({
            'Open': [1.0], 'High': [2.0], 'Low': [0.5], 'Close': [1.5], 'Volume': [100],
            'Datetime': [pd.Timestamp("2023-01-01")]
        })
        sys.modules["yfinance"].download.return_value = real_df

        with patch("pandas.DataFrame.to_csv") as mock_to_csv:
            symbol = "EURUSD"
            timeframe = "H1"
            output_dir = Path("data/test")

            print(f"\nTesting valid symbol: {symbol}")

            result = download_symbol(symbol, timeframe, 1, output_dir)

            if result:
                print("SUCCESS: Function returned True.")
            else:
                print("FAILURE: Function returned False.")

            if mock_to_csv.called:
                print("SUCCESS: to_csv was called.")
            else:
                print("FAILURE: to_csv was NOT called.")

if __name__ == "__main__":
    unittest.main()
