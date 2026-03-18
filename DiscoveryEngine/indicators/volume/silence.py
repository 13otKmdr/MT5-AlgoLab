from ..base import BaseIndicator
import numpy as np
import pandas as pd

class Silence(BaseIndicator):
    """
    Silence indicator.

    Measures market silence by analyzing price movement and volatility.
    Returns two lines: aggressiveness (price momentum) and volatility.
    """
    @property
    def name(self):
        return "SILENCE"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume,
                  my_period=12, buff_size=96, **kwargs):
        """
        Calculate Silence indicator.

        Args:
            my_period: Lookback period for calculation (default: 12)
            buff_size: Buffer size for normalization (default: 96)

        Returns:
            numpy array containing aggressiveness values (0-100 normalized)
        """
        if len(close) < my_period + buff_size:
            return np.full(len(close), np.nan)

        n = len(close)
        result = np.full(n, np.nan)

        # Calculate individual price differences
        diff = close[:-1] - close[1:]

        # Calculate B component based on candle direction
        abs_diff = np.where(close[:-1] > open_p[:-1], diff, -diff)

        # Pad with 0 for the last element to align arrays
        abs_diff = np.append(abs_diff, 0)

        # Vectorized rolling sum over the period length (-1 since loop goes up to my_period - 2)
        B_array = pd.Series(abs_diff).rolling(window=my_period - 1, min_periods=my_period - 1).sum().values

        # Align the sum back to index i
        # (result[i] depends on elements up to i + my_period - 2)
        B_aligned = np.roll(B_array, -(my_period - 2))

        # Normalize aggressiveness
        aggressiveness = B_aligned / my_period

        # Valid calculation range
        valid_indices = np.arange(buff_size, n - my_period + 1)

        # Populate result within bounds
        if len(valid_indices) > 0:
            result[valid_indices] = np.clip(aggressiveness[valid_indices], 0, 100)

        return result
