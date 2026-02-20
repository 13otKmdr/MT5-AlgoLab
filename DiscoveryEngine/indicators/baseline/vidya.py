from ..base import BaseIndicator
import numpy as np
import pandas as pd


class VIDYA(BaseIndicator):
    """
    Variable Index Dynamic Average (VIDYA)

    VIDYA is Chande's adaptive moving average that adjusts based on market volatility.
    It uses the ratio of standard deviations to scale the EMA smoothing factor.

    Formula:
    - k = StdDev(period) / StdDev(histper)
    - sc = 2 / (period + 1)
    - VIDYA[i] = k * sc * Price[i] + (1 - k * sc) * VIDYA[i+1]

    Parameters:
    - period: Short-term period for volatility measurement (default: 9)
    - histper: Long-term period for volatility normalization (default: 30)

    Reference: Tushar Chande, "The New Technical Trader"
    """

    @property
    def name(self):
        return "VIDYA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=9, histper=30, **kwargs):
        """
        Calculate VIDYA indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            period: Short-term period for volatility (default: 9)
            histper: Long-term period for normalization (default: 30)
            **kwargs: Additional parameters

        Returns:
            numpy array: VIDYA values
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        # Edge case: insufficient data
        if len(close) < histper:
            return np.full_like(close, np.nan, dtype=np.float64)

        # Calculate standard deviations
        # Use pandas rolling std for vectorized calculation
        close_series = pd.Series(close)

        # Short-term standard deviation
        std_short = close_series.rolling(window=period, min_periods=1).std().values

        # Long-term standard deviation
        std_long = close_series.rolling(window=histper, min_periods=1).std().values

        # Calculate k (ratio of standard deviations)
        # Vectorized safe division
        epsilon = 1e-10
        k = np.divide(std_short, std_long, out=np.ones_like(std_short), where=std_long > epsilon)

        # Clamp k to reasonable range
        k = np.clip(k, 0.0, 2.0)

        # Calculate smoothing factor
        sc = 2.0 / (period + 1)

        # Calculate adaptive smoothing factor
        adaptive_sc = k * sc

        # Clamp to valid range [0, 1]
        adaptive_sc = np.clip(adaptive_sc, 0.0, 1.0)

        # Initialize result array
        result = np.full_like(close, np.nan, dtype=np.float64)

        # Initialize with first close price at histper-1
        result[histper - 1] = close[histper - 1]

        # Recursive calculation
        prev = result[histper - 1]

        # Optimization: Pre-calculate slices to avoid indexing overhead in loop
        # We process from histper to end
        close_slice = close[histper:]
        alpha_slice = adaptive_sc[histper:]

        # Use a local list for fast append or pre-allocate numpy array and fill it
        # Since we need to update 'prev' based on result, we can't fully vectorise without ufunc.accumulate
        # But we can minimize loop overhead.

        # Direct array assignment is faster than list append
        result_slice = np.empty_like(close_slice)

        for i in range(len(close_slice)):
            alpha = alpha_slice[i]
            # VIDYA formula: alpha * price + (1 - alpha) * prev_val
            prev = alpha * close_slice[i] + (1.0 - alpha) * prev
            result_slice[i] = prev

        result[histper:] = result_slice

        return result
