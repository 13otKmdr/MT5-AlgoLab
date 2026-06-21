from ..base import BaseIndicator
import numpy as np

class ROC(BaseIndicator):
    @property
    def name(self):
        return "ROC"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=12, **kwargs):
        roc = np.zeros(len(close), dtype=np.float64)
        if len(close) > period:
            shifted = close[:-period]
            curr = close[period:]
            mask = shifted != 0
            roc[period:][mask] = ((curr[mask] - shifted[mask]) / shifted[mask]) * 100
        return roc
