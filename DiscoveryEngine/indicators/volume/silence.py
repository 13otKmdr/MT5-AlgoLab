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

        bullish = close > open_p

        diff_bull = close[:-1] - close[1:]
        diff_bear = close[1:] - close[:-1]

        B = np.zeros(n - 1)
        B[bullish[:-1]] = diff_bull[bullish[:-1]]
        B[~bullish[:-1]] = diff_bear[~bullish[:-1]]

        B_sum = pd.Series(B).rolling(window=my_period-1).sum().values

        aggressiveness_full = B_sum / my_period

        start_idx = buff_size
        end_idx = n - my_period + 1

        if end_idx > start_idx:
            agg_slice = aggressiveness_full[start_idx + my_period - 2 : end_idx + my_period - 2]
            result[start_idx:end_idx] = np.clip(agg_slice, 0, 100)

        return result
