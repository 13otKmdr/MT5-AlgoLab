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
        sma = pd.Series(typical_price).rolling(window=period).mean().values

        cci = np.zeros(len(close))
        for i in range(period - 1, len(close)):
            mean_dev = np.mean(np.abs(typical_price[i - period + 1:i + 1] - sma[i]))
            if mean_dev != 0:
                cci[i] = (typical_price[i] - sma[i]) / (0.015 * mean_dev)
        return cci
