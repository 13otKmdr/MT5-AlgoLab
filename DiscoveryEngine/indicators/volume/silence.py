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

        # Vectorized calculation for aggressiveness
        bullish = close > open_p
        next_close = np.roll(close, -1)

        # Calculate individual B terms
        b_term = np.where(bullish, close - next_close, next_close - close)

        # Calculate rolling sum of B terms over (my_period - 1) window
        W = my_period - 1
        rolling_b = pd.Series(b_term).rolling(window=W).sum().values

        # Valid indices range from buff_size to n - my_period
        valid_i_start = buff_size
        valid_i_end = n - my_period + 1
        idx = np.arange(valid_i_start, valid_i_end)

        # The sum for index i ends at i + W - 1
        k = idx + W - 1
        aggressiveness = rolling_b[k] / my_period

        # Normalize aggressiveness to 0-100 scale
        result[idx] = np.clip(aggressiveness, 0, 100)

        return result
