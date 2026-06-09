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

        # 1. Vectorize price movement per bar calculation
        # Difference between current close and next close
        diff_forward = close[:-1] - close[1:]
        # Difference between next close and current close
        diff_backward = close[1:] - close[:-1]

        # Bullish candle condition
        bullish = close[:-1] > open_p[:-1]

        # Combine differences based on condition
        val = np.where(bullish, diff_forward, diff_backward)

        # 2. Vectorized rolling sum of price movements
        roll_sum = pd.Series(val).rolling(window=my_period - 1).sum().values

        # 3. Apply results back to the array
        i_start = buff_size
        i_end = n - my_period + 1

        # Determine target indices
        i_indices = np.arange(i_start, i_end)

        # Determine source indices in rolling sum array
        roll_indices = i_indices + my_period - 2

        # Fetch sum and calculate aggressiveness
        B_array = roll_sum[roll_indices]
        aggressiveness = B_array / my_period

        # Map values directly into the result array
        result[i_indices] = np.clip(aggressiveness, 0, 100)

        return result
