from ..base import BaseIndicator
import numpy as np

class SMMA(BaseIndicator):
    @property
    def name(self):
        return "SMMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        smma = np.zeros_like(close)
        smma[period-1] = np.mean(close[:period])
        for i in range(period, len(close)):
            smma[i] = (smma[i-1] * (period - 1) + close[i]) / period
        return smma
