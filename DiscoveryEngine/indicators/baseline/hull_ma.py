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
        close = np.asarray(close, dtype=np.float64)
        n = len(close)

        if n < period:
            return np.full(n, np.nan)

        half_period = int(period / 2)
        sqrt_period = int(np.sqrt(period))
        
        def _wma(arr, length):
            if len(arr) < length:
                return np.full(len(arr), np.nan)

            weights = np.arange(1, length + 1)
            weights_sum = weights.sum()

            # Use convolution for fast weighted moving average
            # We reverse weights because convolution is sum(f[m]*g[n-m])
            # To get dot product sum(arr[i]*weights[i]), we need reversed weights
            wma_valid = np.convolve(arr, weights[::-1], mode='valid') / weights_sum

            # Pad with NaNs at the beginning
            result = np.full(len(arr), np.nan)
            result[length-1:] = wma_valid
            return result

        wma_half = _wma(close, half_period)
        wma_full = _wma(close, period)
        
        # 2 * WMA(n/2) - WMA(n)
        # Note: wma_full will have more NaNs at start than wma_half.
        # Operations with NaNs result in NaNs, which is correct.
        raw_hma = 2 * wma_half - wma_full

        # HMA = WMA(raw_hma, sqrt(n))
        # raw_hma starts having valid values at index period-1.
        # But for _wma to work on it, we just pass the whole array (with NaNs).
        # np.convolve propagates NaNs correctly (any NaN in window -> NaN output).
        # So we don't need to slice off NaNs manually.
        hma = _wma(raw_hma, sqrt_period)

        return hma
