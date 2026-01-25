from ..base import BaseIndicator
import numpy as np
import pandas as pd

class DonchianWidth(BaseIndicator):
    @property
    def name(self):
        return "DonchianWidth"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        upper = pd.Series(high).rolling(period).max().values
        lower = pd.Series(low).rolling(period).min().values
        middle = (upper + lower) / 2
        
        # Safe division
        mask = middle != 0
        width = np.zeros_like(close)
        width[mask] = (upper[mask] - lower[mask]) / middle[mask] * 100
        return width
