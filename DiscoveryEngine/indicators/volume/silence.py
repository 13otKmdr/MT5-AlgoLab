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

        # Ensure pure numpy arrays to prevent pandas index alignment issues
        open_arr = np.asarray(open_p)
        close_arr = np.asarray(close)

        valid_indices = np.arange(buff_size, n - my_period + 1)
        if len(valid_indices) == 0:
            return result

        if my_period > 1:
            # Vectorized B calculation using pure numpy operations for max performance
            # diff[x] is the price difference for the candle at index x
            diff = np.where(close_arr[:-1] > open_arr[:-1],
                            close_arr[:-1] - close_arr[1:],
                            close_arr[1:] - close_arr[:-1])

            # Fast rolling sum using convolve
            B_vals = np.convolve(diff, np.ones(my_period - 1), mode='valid')

            # Extract the correct window corresponding to the loop iterations
            B_for_valid = B_vals[valid_indices]

            # Calculate aggressiveness
            aggr_vec = B_for_valid / my_period

            # Normalize aggressiveness to 0-100 scale and store in result
            result[valid_indices] = np.clip(aggr_vec, 0, 100)
        else:
            # Edge case handling for my_period <= 1 where B evaluates to 0
            result[valid_indices] = 0.0

        return result
