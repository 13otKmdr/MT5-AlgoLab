from ..base import BaseIndicator
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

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
        sma = pd.Series(typical_price).rolling(window=period).mean().values

        cci = np.zeros(len(close))

        if len(close) < period:
            return cci

        typical_price_np = np.asarray(typical_price)
        windows = sliding_window_view(typical_price_np, window_shape=period)
        sma_valid = sma[period - 1:]

        abs_diff = np.abs(windows - sma_valid[:, None])
        mean_dev = np.mean(abs_diff, axis=1)

        numerator = typical_price_np[period - 1:] - sma_valid
        denominator = 0.015 * mean_dev

        with np.errstate(divide='ignore', invalid='ignore'):
            result_valid = np.divide(numerator, denominator, out=np.zeros_like(numerator), where=mean_dev != 0)

        cci[period - 1:] = result_valid

        return cci
