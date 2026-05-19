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
        if len(ema3) > 1:
            ema3_curr = ema3[1:]
            ema3_prev = ema3[:-1]
            mask = ema3_prev != 0
            trix[1:][mask] = ((ema3_curr[mask] - ema3_prev[mask]) / ema3_prev[mask]) * 10000
        return trix
