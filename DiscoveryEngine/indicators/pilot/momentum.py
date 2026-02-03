from ..base import BaseIndicator
import numpy as np

class Momentum(BaseIndicator):
    @property
    def name(self):
        return "Momentum"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        """
        Momentum Indicator

        Measures the rate of change (speed) of price movements.
        Compares current price with price N periods ago.

        Parameters
        ----------
        close : np.ndarray
            Close prices
        period : int, default=10
            Number of periods to look back

        Returns
        -------
        np.ndarray
            Momentum values (difference between current and past price)
        """
        mom = np.zeros_like(close)
        if len(close) > period:
            mom[period:] = close[period:] - close[:-period]
        return mom
