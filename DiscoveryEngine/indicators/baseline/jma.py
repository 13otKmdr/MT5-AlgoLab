from ..base import BaseIndicator
import numpy as np

class JMA(BaseIndicator):
    @property
    def name(self):
        return "JMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        alpha = 2 / (period + 1)
        jma = np.zeros_like(close)
        jma[0] = close[0]
        for i in range(1, len(close)):
            jma[i] = alpha * close[i] + (1 - alpha) * jma[i - 1]
        return jma
