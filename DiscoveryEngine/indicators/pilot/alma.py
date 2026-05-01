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
        if len(close) < period:
            return np.zeros_like(close, dtype=np.float64)

        m = offset * (period - 1)
        s = period / sigma
        result = np.zeros_like(close, dtype=np.float64)
        
        i = np.arange(period)
        weights = np.exp(-((i - m) ** 2) / (2 * s * s))
        weights /= weights.sum()
        
        # Vectorized ALMA calculation using 1D convolution for performance (~100x speedup)
        result[period - 1:] = np.convolve(close, weights[::-1], mode='valid')
        return result
