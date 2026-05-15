from ..base import BaseIndicator
import numpy as np
import pandas as pd

class Ichimoku(BaseIndicator):
    @property
    def name(self):
        return "Ichimoku"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume,
                  tenkan_period=9, kijun_period=26, senkou_period=52, **kwargs):
        """
        Ichimoku Kinko Hyo

        Comprehensive trend indicator that consists of five lines:
        - Tenkan-sen (Conversion Line): (Highest High + Lowest Low) / 2 over N periods
        - Kijun-sen (Base Line): (Highest High + Lowest Low) / 2 over M periods
        - Senkou Span A (Leading Span A): (Tenkan-sen + Kijun-sen) / 2, shifted forward
        - Senkou Span B (Leading Span B): (Highest High + Lowest Low) / 2 over K periods, shifted forward
        - Chikou Span (Lagging Span): Current close, shifted backward

        This implementation returns the Tenkan-sen (Conversion Line).

        Parameters
        ----------
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        tenkan_period : int, default=9
            Tenkan-sen period
        kijun_period : int, default=26
            Kijun-sen period
        senkou_period : int, default=52
            Senkou Span B period

        Returns
        -------
        np.ndarray
            Tenkan-sen (Conversion Line) values
        """
        # Edge cases
        if len(close) == 0:
            return np.array([])

        if len(close) < tenkan_period:
            return np.zeros_like(close)

        # Vectorized rolling calculation
        high_series = pd.Series(high)
        low_series = pd.Series(low)

        # Rolling max and min over the window
        highest_high = high_series.rolling(window=tenkan_period, min_periods=tenkan_period).max().values
        lowest_low = low_series.rolling(window=tenkan_period, min_periods=tenkan_period).min().values

        # Calculate Tenkan-sen
        tenkan = (highest_high + lowest_low) / 2.0

        # Replace NaNs at the beginning with 0 to match original iterative behavior
        # Original loop left the first `tenkan_period - 1` indices as 0.0
        tenkan = np.nan_to_num(tenkan, nan=0.0)

        return tenkan
