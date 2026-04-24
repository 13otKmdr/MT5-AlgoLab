from ..base import BaseIndicator
import numpy as np
import pandas as pd

class CCI(BaseIndicator):
    @property
    def name(self):
        return "CCI"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        """
        Commodity Channel Index (CCI)

        Measures the deviation of price from its statistical mean.
        Identifies cyclical trends in commodities and other instruments.

        Formula: (Typical Price - SMA) / (0.015 * Mean Deviation)
        where Typical Price = (High + Low + Close) / 3

        Parameters
        ----------
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        period : int, default=20
            CCI period

        Returns
        -------
        np.ndarray
            CCI values
        """
        typical_price = (high + low + close) / 3

        # Calculate SMA using vectorized rolling mean
        sma = pd.Series(typical_price).rolling(window=period).mean().values

        cci = np.zeros_like(close)

        # Replace O(N*period) explicit Python loop with vectorized sliding_window_view
        if len(close) >= period:
            # Create sliding windows of typical_price
            windows = np.lib.stride_tricks.sliding_window_view(typical_price, window_shape=period)

            # Match the valid SMA values with the sliding windows
            sma_valid = sma[period - 1:]

            # Calculate mean absolute deviation for each window against its SMA
            # Broadcasting sma_valid to subtract from each element in the window
            mean_dev = np.mean(np.abs(windows - sma_valid[:, None]), axis=1)

            # Calculate CCI
            mask = mean_dev != 0

            # We only assign to the valid part of cci array (from period-1 onwards)
            cci_valid = np.zeros_like(sma_valid)

            typical_valid = typical_price[period - 1:]

            # Apply the formula where mean_dev != 0 to prevent division by zero
            cci_valid[mask] = (typical_valid[mask] - sma_valid[mask]) / (0.015 * mean_dev[mask])

            # Assign valid part back to the original cci array
            cci[period - 1:] = cci_valid

        return cci
