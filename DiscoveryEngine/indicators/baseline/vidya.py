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

        # Initialize result array
        result = np.full_like(close, np.nan, dtype=np.float64)

        # Calculate smoothing factor
        sc = 2.0 / (period + 1)

        # Initialize with first close price
        result[histper - 1] = close[histper - 1]

        # Calculate VIDYA for each bar (from oldest to newest in Python indexing)
        for i in range(histper, len(close)):
            # Calculate k (ratio of standard deviations)
            # Add epsilon to prevent division by zero
            epsilon = 1e-10
            if std_long[i] > epsilon:
                k = std_short[i] / std_long[i]
            else:
                k = 1.0

            # Clamp k to reasonable range
            k = max(0.0, min(2.0, k))

            # Calculate adaptive smoothing factor
            adaptive_sc = k * sc

            # Clamp to valid range [0, 1]
            adaptive_sc = max(0.0, min(1.0, adaptive_sc))

            # Calculate VIDYA
            if not np.isnan(result[i - 1]):
                result[i] = adaptive_sc * close[i] + (1 - adaptive_sc) * result[i - 1]
            else:
                result[i] = close[i]

        return result
