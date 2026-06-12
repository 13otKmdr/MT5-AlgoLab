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
        # ⚡ Bolt Optimization: Replaced O(N) np.roll (which makes a copy and wraps incorrectly)
        # with O(1) vectorized array slicing for the 'change' calculation.
        change = np.zeros_like(close)
        if len(close) > period:
            change[period:] = np.abs(close[period:] - close[:-period])
        else:
            return close.copy()

        volatility = pd.Series(np.abs(np.diff(close, prepend=close[0]))).rolling(period).sum().values
        
        er = np.zeros_like(close)
        
        # Safe division
        mask = ~np.isnan(volatility) & (volatility != 0)
        er[mask] = change[mask] / volatility[mask]
        
        fastest = 2 / (fast + 1)
        slowest = 2 / (slow + 1)
        sc = (er * (fastest - slowest) + slowest) ** 2
        
        kama = np.zeros_like(close)
        kama[:period] = close[:period]

        for i in range(period, len(close)):
            if np.isnan(sc[i]):
                kama[i] = kama[i-1]
            else:
                kama[i] = kama[i-1] + sc[i] * (close[i] - kama[i-1])

        return kama
