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
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        # Edge case: insufficient data
        if len(close) < period:
            return np.zeros_like(close, dtype=np.float64)

        n = len(close)

        typical_price = (high + low + close) / 3.0
        sma = pd.Series(typical_price).rolling(window=period).mean().values

        cci = np.zeros(n, dtype=np.float64)

        # Vectorized Mean Absolute Deviation using sliding window view
        from numpy.lib.stride_tricks import sliding_window_view

        if n >= period:
            # Create sliding windows of typical_price of size `period`
            windows = sliding_window_view(typical_price, window_shape=period)

            # Calculate absolute deviations
            # sma[period-1:] is the corresponding moving average value for each window
            abs_devs = np.abs(windows - sma[period-1:][:, np.newaxis])

            # Calculate mean of absolute deviations
            mad = np.mean(abs_devs, axis=1)

            # Calculate CCI
            mask = mad != 0

            valid_idx = np.where(mask)[0]

            # Map back to original indices
            orig_valid_idx = period - 1 + valid_idx

            cci[orig_valid_idx] = (typical_price[orig_valid_idx] - sma[orig_valid_idx]) / (0.015 * mad[valid_idx])

        return cci
