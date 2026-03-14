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
        change = np.zeros_like(close)
        change[period:] = np.abs(close[period:] - close[:-period])

        volatility = np.zeros_like(close)
        vol_sum = pd.Series(np.abs(np.diff(close, prepend=close[0]))).rolling(period).sum().values
        # Safe assignment
        mask_vol = ~np.isnan(vol_sum)
        volatility[mask_vol] = vol_sum[mask_vol]
        
        er = np.zeros_like(close)
        
        # Safe division
        mask = volatility != 0
        er[mask] = change[mask] / volatility[mask]
        
        fastest = 2 / (fast + 1)
        slowest = 2 / (slow + 1)
        sc = (er * (fastest - slowest) + slowest) ** 2
        
        kama = np.zeros_like(close)
        kama[0] = close[0]
        for i in range(1, len(close)):
            kama[i] = kama[i-1] + sc[i] * (close[i] - kama[i-1])
        return kama
