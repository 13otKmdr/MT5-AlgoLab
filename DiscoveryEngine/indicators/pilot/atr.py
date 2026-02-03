from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ATR(BaseIndicator):
    @property
    def name(self):
        return "ATR"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        """
        Average True Range (ATR)

        Measures market volatility by calculating the average range
        between high and low prices, accounting for gaps.

        True Range is the maximum of:
        - High - Low
        - |High - Previous Close|
        - |Low - Previous Close|

        Parameters
        ----------
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        period : int, default=14
            ATR period

        Returns
        -------
        np.ndarray
            ATR values
        """
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period).mean().values
