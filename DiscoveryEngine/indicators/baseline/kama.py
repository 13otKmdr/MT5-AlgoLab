from ..base import BaseIndicator
import numpy as np
import pandas as pd

class KAMA(BaseIndicator):
    @property
    def name(self):
        return "KAMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=10, fast=2, slow=30, **kwargs):
        # ⚡ Bolt: Fixed change calculation. np.roll() was wrapping values from the end
        # of the array to the beginning, causing incorrect change values for the first
        # 'period' elements. Slicing prevents this and avoids wrap-around bugs.
        change = np.zeros_like(close)
        if len(close) > period:
            change[period:] = np.abs(close[period:] - close[:-period])

        volatility = pd.Series(np.abs(np.diff(close, prepend=close[0]))).rolling(period).sum().values
        
        er = np.zeros_like(close)
        
        # Safe division
        mask = (volatility != 0) & (~np.isnan(volatility))
        er[mask] = change[mask] / volatility[mask]
        
        fastest = 2 / (fast + 1)
        slowest = 2 / (slow + 1)
        sc = (er * (fastest - slowest) + slowest) ** 2
        
        kama = np.zeros_like(close)
        kama[0] = close[0]
        for i in range(1, len(close)):
            kama[i] = kama[i-1] + sc[i] * (close[i] - kama[i-1])
        return kama
