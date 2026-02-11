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
        # Calculate change using diff to avoid wrap-around with np.roll
        change = pd.Series(close).diff(period).abs().values
        volatility = pd.Series(np.abs(np.diff(close, prepend=close[0]))).rolling(period).sum().values
        
        er = np.zeros_like(close)
        
        # Safe division
        mask = (volatility != 0) & ~np.isnan(volatility) & ~np.isnan(change)
        er[mask] = change[mask] / volatility[mask]
        
        fastest = 2 / (fast + 1)
        slowest = 2 / (slow + 1)
        sc = (er * (fastest - slowest) + slowest) ** 2
        
        kama = np.zeros_like(close)
        kama[0] = close[0]
        # Mask NaNs in sc to prevent propagation
        sc = np.nan_to_num(sc, nan=0.0)

        for i in range(1, len(close)):
            kama[i] = kama[i-1] + sc[i] * (close[i] - kama[i-1])
        return kama
