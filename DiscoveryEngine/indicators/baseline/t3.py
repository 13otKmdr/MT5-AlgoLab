from ..base import BaseIndicator
import numpy as np
import pandas as pd

class T3(BaseIndicator):
    @property
    def name(self):
        return "T3"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=5, vfactor=0.7, **kwargs):
        c1 = -vfactor ** 3
        c2 = 3 * vfactor ** 2 + 3 * vfactor ** 3
        c3 = -6 * vfactor ** 2 - 3 * vfactor - 3 * vfactor ** 3
        c4 = 1 + 3 * vfactor + vfactor ** 3 + 3 * vfactor ** 2
        
        ema1 = pd.Series(close).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        ema3 = pd.Series(ema2).ewm(span=period, adjust=False).mean().values
        ema4 = pd.Series(ema3).ewm(span=period, adjust=False).mean().values
        ema5 = pd.Series(ema4).ewm(span=period, adjust=False).mean().values
        ema6 = pd.Series(ema5).ewm(span=period, adjust=False).mean().values
        
        return c1 * ema6 + c2 * ema5 + c3 * ema4 + c4 * ema3
