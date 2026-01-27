from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ChaikinVolatility(BaseIndicator):
    @property
    def name(self):
        return "ChaikinVolatility"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        hl_diff = high - low
        ema = pd.Series(hl_diff).ewm(span=period, adjust=False).mean().values
        cv = np.zeros(len(high))
        for i in range(period, len(high)):
            if ema[i - period] != 0:
                cv[i] = ((ema[i] - ema[i - period]) / ema[i - period]) * 100
        return cv
