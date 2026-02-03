from ..base import BaseIndicator
import numpy as np
import pandas as pd

class RSI(BaseIndicator):
    @property
    def name(self):
        return "RSI"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        """
        Relative Strength Index (RSI)

        WARNING: DO NOT USE AS TRIGGER OR EXIT INDICATOR
        Generates zero-trade strategies in current DiscoveryEngine implementation.

        Measures momentum by comparing upward and downward price movements.
        Formula: 100 - (100 / (1 + RS))
        where RS = Average Gain / Average Loss

        Parameters
        ----------
        close : np.ndarray
            Close prices
        period : int, default=14
            RSI period

        Returns
        -------
        np.ndarray
            RSI values (0-100)
        """
        delta = np.diff(close, prepend=close[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)

        avg_gain = pd.Series(gain).rolling(window=period).mean().values
        avg_loss = pd.Series(loss).rolling(window=period).mean().values

        rs = avg_gain / (avg_loss + 1e-10)
        return 100 - (100 / (1 + rs))
