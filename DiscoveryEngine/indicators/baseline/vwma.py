from ..base import BaseIndicator
import numpy as np

class VWMA(BaseIndicator):
    @property
    def name(self):
        return "VWMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        # Edge case: insufficient data
        if len(close) < period:
            return np.full_like(close, np.nan, dtype=np.float64)

        pv = close * volume

        # Vectorized calculation using numpy convolve (moving sum)
        vwma = np.full_like(close, np.nan, dtype=np.float64)

        num = np.convolve(pv, np.ones(period), mode='valid')
        den = np.convolve(volume, np.ones(period), mode='valid')

        # safe division
        mask = den != 0
        vwma_valid = np.full_like(num, np.nan, dtype=np.float64)
        vwma_valid[mask] = num[mask] / den[mask]

        vwma[period-1:] = vwma_valid

        return vwma
