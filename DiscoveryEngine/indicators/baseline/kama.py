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
        change = np.abs(close - np.roll(close, period))
        volatility = pd.Series(np.abs(np.diff(close, prepend=close[0]))).rolling(period).sum().values
        
        er = np.zeros_like(close)
        
        # Safe division
        # Need to handle NaN in volatility, which comes from rolling sum
        mask = (volatility != 0) & ~np.isnan(volatility)
        er[mask] = change[mask] / volatility[mask]
        
        fastest = 2 / (fast + 1)
        slowest = 2 / (slow + 1)

        # We also need to handle NaNs in ER for SC calculation
        sc = np.zeros_like(close)
        sc[mask] = (er[mask] * (fastest - slowest) + slowest) ** 2
        # Use slowest for NaN/0 volatility periods to avoid NaN propagation
        sc[~mask] = slowest ** 2
        
        kama = np.zeros_like(close)
        kama[0] = close[0]
        for i in range(1, len(close)):
            kama[i] = kama[i-1] + sc[i] * (close[i] - kama[i-1])
        return kama
