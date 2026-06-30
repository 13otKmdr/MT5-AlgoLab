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

        # Pre-calculate difference between consecutive close prices
        diff = close[:-1] - close[1:]

        # Calculate price movement (B value) for each individual candle
        B_val = np.zeros_like(close)
        B_val[:-1] = np.where(close[:-1] > open_p[:-1], diff, -diff)

        # Calculate rolling sum of price movements
        roll_sum = pd.Series(B_val).rolling(window=my_period-1).sum().values

        # Assign aggressiveness to result array
        idx = np.arange(buff_size, n - my_period + 1)
        if len(idx) > 0:
            result[idx] = np.clip(roll_sum[idx + my_period - 2] / my_period, 0, 100)

        return result
