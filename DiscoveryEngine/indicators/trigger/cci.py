from ..base import BaseIndicator
import numpy as np
import pandas as pd

class CCI(BaseIndicator):
    @property
    def name(self):
        return "CCI"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        typical_price = (high + low + close) / 3
        sma = pd.Series(typical_price).rolling(window=period).mean().values
        
        cci = np.zeros(len(close))
        for i in range(period - 1, len(close)):
            mean_dev = np.mean(np.abs(typical_price[i - period + 1:i + 1] - sma[i]))
            if mean_dev != 0:
                cci[i] = (typical_price[i] - sma[i]) / (0.015 * mean_dev)
        return cci
