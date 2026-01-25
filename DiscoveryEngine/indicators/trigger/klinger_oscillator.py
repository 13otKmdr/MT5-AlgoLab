from ..base import BaseIndicator
import numpy as np
import pandas as pd

class KlingerOscillator(BaseIndicator):
    @property
    def name(self):
        return "KlingerOscillator"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, **kwargs):
        hlc = (high + low + close) / 3
        dm = high - low
        trend = np.where(hlc > np.roll(hlc, 1), 1, -1)
        vf = volume * trend * dm
        
        ema34 = pd.Series(vf).ewm(span=34, adjust=False).mean().values
        ema55 = pd.Series(vf).ewm(span=55, adjust=False).mean().values
        
        return ema34 - ema55
