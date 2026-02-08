from ..base import BaseIndicator
import numpy as np

class HullMA(BaseIndicator):
    @property
    def name(self):
        return "HullMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        # Ensure close is a numpy array
        close = np.asarray(close)

        half_period = int(period / 2)
        sqrt_period = int(np.sqrt(period))
        
        wma_half = self._wma(close, half_period)
        wma_full = self._wma(close, period)
        
        raw_hma = 2 * wma_half - wma_full
        hma = self._wma(raw_hma, sqrt_period)
        return hma

    def _wma(self, x, n):
        """Calculates Weighted Moving Average efficiently using convolution."""
        if len(x) < n:
            return np.full(len(x), np.nan)

        weights = np.arange(1, n + 1)
        w_sum = weights.sum()

        # Convolve using weights[::-1] to achieve dot product behavior:
        # result[i] = sum(x[k] * w[i-k])
        # With reversed weights, w'[k] = w[N-1-k]
        # result[i] corresponds to dot product of x window and original weights
        result = np.convolve(x, weights[::-1], mode='valid') / w_sum

        # Pad with NaNs at the beginning to match original length
        padding = np.full(n - 1, np.nan)
        return np.concatenate((padding, result))
