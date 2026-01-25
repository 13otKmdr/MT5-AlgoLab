from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ATR(BaseIndicator):
    @property
    def name(self):
        return "ATR"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period).mean().values
