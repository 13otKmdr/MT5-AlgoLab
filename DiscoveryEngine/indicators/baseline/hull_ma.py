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
        # Convert to numpy array if not already
        prices = close if isinstance(close, np.ndarray) else np.array(close)

        # Ensure we have enough data
        if len(prices) < period:
            return np.full_like(prices, np.nan, dtype=np.float64)

        half_period = int(period / 2)
        sqrt_period = int(np.sqrt(period))
        
        # Helper for Weighted Moving Average using convolution
        def wma(data, period):
            if len(data) < period:
                return np.full_like(data, np.nan, dtype=np.float64)

            weights = np.arange(1, period + 1)
            # Use convolve with reversed weights for dot product behavior
            # mode='valid' returns only fully overlapping segments
            # We must handle NaNs in input data (propagate them correctly)
            # np.convolve handles NaNs automatically (any NaN in window -> result NaN)
            wma_valid = np.convolve(data, weights[::-1], mode='valid') / weights.sum()

            # Pad with NaNs at the beginning to match original length
            pad_size = period - 1
            if pad_size > 0:
                result = np.concatenate((np.full(pad_size, np.nan), wma_valid))
            else:
                result = wma_valid

            return result

        wma_half = wma(prices, half_period)
        wma_full = wma(prices, period)
        
        raw_hma = 2 * wma_half - wma_full

        hma = wma(raw_hma, sqrt_period)

        return hma
