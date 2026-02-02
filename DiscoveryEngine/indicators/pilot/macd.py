from ..base import BaseIndicator
import numpy as np
import pandas as pd

class MACD(BaseIndicator):
    @property
    def name(self):
        return "MACD"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, fast=12, slow=26, signal=9, **kwargs):
        """
        Moving Average Convergence Divergence (MACD)

        Trend-following momentum indicator that shows the relationship
        between two EMAs of price.

        Components:
        - MACD Line = EMA(fast) - EMA(slow)
        - Signal Line = EMA(MACD Line, signal_period)
        - MACD Histogram = MACD Line - Signal Line

        This implementation returns the MACD Histogram.

        Parameters
        ----------
        close : np.ndarray
            Close prices
        fast : int, default=12
            Fast EMA period
        slow : int, default=26
            Slow EMA period
        signal : int, default=9
            Signal line EMA period

        Returns
        -------
        np.ndarray
            MACD Histogram values
        """
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd_line = ema_fast - ema_slow
        signal_line = pd.Series(macd_line).ewm(span=signal, adjust=False).mean().values
        return macd_line - signal_line
