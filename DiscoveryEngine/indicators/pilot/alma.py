from ..base import BaseIndicator
import numpy as np

class ALMA(BaseIndicator):
    @property
    def name(self):
        return "ALMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=9, offset=0.85, sigma=6, **kwargs):
        m = offset * (period - 1)
        s = period / sigma
        result = np.zeros_like(close)
        weights = np.zeros(period)
        
        for i in range(period):
            weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
        weights /= weights.sum()
        
        for i in range(period - 1, len(close)):
            result[i] = np.dot(close[i - period + 1:i + 1], weights)
        return result
