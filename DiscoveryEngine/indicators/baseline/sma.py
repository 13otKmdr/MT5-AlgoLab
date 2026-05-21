from ..base import BaseIndicator
import numpy as np

class SMA(BaseIndicator):
    @property
    def name(self):
        return "SMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        # Edge case: insufficient data
        if len(close) < period:
            return np.full_like(close, np.nan, dtype=np.float64)

        # Vectorized calculation using numpy convolve (moving average)
        res = np.full_like(close, np.nan, dtype=np.float64)
        res[period-1:] = np.convolve(close, np.ones(period)/period, mode='valid')
        return res
