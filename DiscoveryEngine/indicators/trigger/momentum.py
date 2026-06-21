from ..base import BaseIndicator
import numpy as np

class Momentum(BaseIndicator):
    @property
    def name(self):
        return "Momentum"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        mom = np.zeros(len(close), dtype=np.float64)
        if len(close) > period:
            mom[period:] = close[period:] - close[:-period]
        return mom
