from ..base import BaseIndicator
import numpy as np
import pandas as pd

class UltimateOscillator(BaseIndicator):
    @property
    def name(self):
        return "UltimateOscillator"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, **kwargs):
        bp = close - np.minimum(low, np.roll(close, 1))
        tr = np.maximum(high, np.roll(close, 1)) - np.minimum(low, np.roll(close, 1))
        
        avg7 = pd.Series(bp).rolling(7).sum().values / pd.Series(tr).rolling(7).sum().values
        avg14 = pd.Series(bp).rolling(14).sum().values / pd.Series(tr).rolling(14).sum().values
        avg28 = pd.Series(bp).rolling(28).sum().values / pd.Series(tr).rolling(28).sum().values
        
        return 100 * ((4 * avg7 + 2 * avg14 + avg28) / 7)
