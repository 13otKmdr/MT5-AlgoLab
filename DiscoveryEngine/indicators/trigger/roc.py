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
        for i in range(period, len(close)):
            if close[i - period] != 0:
                roc[i] = ((close[i] - close[i - period]) / close[i - period]) * 100
        return roc
