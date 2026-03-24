from ..base import BaseIndicator
import numpy as np
import pandas as pd

class TRIX(BaseIndicator):
    @property
    def name(self):
        return "TRIX"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        ema1 = pd.Series(close).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
        
        trix = np.zeros(len(close))

        # Optimize TRIX calculation with vectorized NumPy operations
        # This replaces an O(n) loop with highly efficient C-backed vector math
        if len(ema3) > 1:
            prev_ema3 = ema3[:-1]
            curr_ema3 = ema3[1:]

            with np.errstate(divide='ignore', invalid='ignore'):
                trix_calc = ((curr_ema3 - prev_ema3) / prev_ema3) * 10000
                trix[1:] = np.where(prev_ema3 != 0, trix_calc, 0)

        return trix
