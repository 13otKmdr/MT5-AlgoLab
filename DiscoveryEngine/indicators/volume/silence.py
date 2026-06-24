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
        # B value represents price movement
        diff = close[:-1] - close[1:]
        is_bull = close[:-1] > open_p[:-1]
        terms = np.where(is_bull, diff, -diff)

        # Calculate B for all periods using a rolling sum
        # B_all[idx] corresponds to sum from idx - (my_period-2) to idx
        B_all = pd.Series(terms).rolling(window=my_period-1).sum().values

        aggressiveness = B_all / my_period

        # Apply the aggressiveness values to the correct indices
        start_idx = buff_size
        end_idx = n - my_period + 1

        # Vectorized assignment with clipping
        s1 = start_idx + my_period - 2
        s2 = end_idx + my_period - 2
        agg_slice = aggressiveness[s1:s2]
        result[start_idx:end_idx] = np.clip(agg_slice, 0, 100)

        return result
