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
        roc = np.zeros(len(close))
        if len(close) <= period:
            return roc

        prev_close = close[:-period]
        curr_close = close[period:]
        mask = prev_close != 0
        roc[period:][mask] = (
            (curr_close[mask] - prev_close[mask]) / prev_close[mask]
        ) * 100
        return roc
