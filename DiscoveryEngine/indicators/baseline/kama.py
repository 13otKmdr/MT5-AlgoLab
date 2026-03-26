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
        if len(close) == 0:
            return np.array([])

        # The previous code had a wrap-around bug because of np.roll(close, period).
        # We replace this with proper array slicing to prevent wrap-around bugs and NaNs.
        change = np.zeros_like(close, dtype=np.float64)
        if len(close) > period:
            change[period:] = np.abs(close[period:] - close[:-period])

        volatility = pd.Series(np.abs(np.diff(close, prepend=close[0]))).rolling(period).sum().values
        
        er = np.zeros_like(close, dtype=np.float64)

        # Combine masks: valid indices (not NaN) and non-zero volatility to avoid division by zero
        # Pandas rolling leaves NaNs in the first 'period - 1' elements
        valid_mask = ~np.isnan(volatility)
        nonzero_mask = volatility != 0
        mask = valid_mask & nonzero_mask
        
        er[mask] = change[mask] / volatility[mask]
        
        fastest = 2.0 / (fast + 1.0)
        slowest = 2.0 / (slow + 1.0)

        # We need to compute sc using the 'er' array. We compute it across the whole array.
        # This resolves the issue where NaNs in sc propagated to kama.
        sc = (er * (fastest - slowest) + slowest) ** 2
        
        kama = np.zeros_like(close, dtype=np.float64)

        if len(close) > 0:
            kama[0] = close[0]

            if len(close) > 1:
                sc_slice = sc[1:]
                close_slice = close[1:]
                kama_slice = np.empty_like(close_slice)

                prev = kama[0]
                for i in range(len(close_slice)):
                    prev = prev + sc_slice[i] * (close_slice[i] - prev)
                    kama_slice[i] = prev

                kama[1:] = kama_slice

        return kama
