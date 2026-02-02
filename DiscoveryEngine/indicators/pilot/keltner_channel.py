from ..base import BaseIndicator
import numpy as np
import pandas as pd

class KeltnerChannel(BaseIndicator):
    @property
    def name(self):
        return "KeltnerChannel"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=20, multiplier=2, **kwargs):
        """
        Keltner Channel

        Volatility-based indicator that consists of three lines:
        - Middle Line: EMA of close prices
        - Upper Band: EMA + (multiplier * ATR)
        - Lower Band: EMA - (multiplier * ATR)

        This implementation returns the middle line (EMA).

        Parameters
        ----------
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        period : int, default=20
            EMA and ATR period
        multiplier : float, default=2
            ATR multiplier for bands

        Returns
        -------
        np.ndarray
            Keltner Channel middle line (EMA)
        """
        ema = pd.Series(close).ewm(span=period, adjust=False).mean().values

        # Calculate ATR
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        atr = pd.Series(tr).rolling(period).mean().values

        # Upper and Lower bands (calculated but not returned)
        # upper = ema + (multiplier * atr)
        # lower = ema - (multiplier * atr)

        return ema
