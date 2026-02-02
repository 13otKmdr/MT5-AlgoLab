from ..base import BaseIndicator
import numpy as np
import pandas as pd

class DEMA(BaseIndicator):
    @property
    def name(self):
        return "DEMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        """
        Double Exponential Moving Average (DEMA)

        A faster moving average that reduces lag by combining
        a single EMA with a double-smoothed EMA.
        Formula: 2 * EMA - EMA(EMA)

        Parameters
        ----------
        close : np.ndarray
            Close prices
        period : int, default=14
            EMA period

        Returns
        -------
        np.ndarray
            DEMA values
        """
        ema1 = pd.Series(close).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        return 2 * ema1 - ema2
