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
        # Vectorize weights calculation
        i = np.arange(period)
        weights = np.exp(-((i - m) ** 2) / (2 * s * s))
        weights /= weights.sum()
        
        # Handle edge case where data is shorter than period
        if len(close) < period:
            return result

        # Vectorized implementation using convolution
        # np.convolve with mode='valid' returns the dot product of the sliding window
        # We reverse weights because convolution definition is sum(f[m]g[n-m])
        result[period - 1:] = np.convolve(close, weights[::-1], mode='valid')
        return result
