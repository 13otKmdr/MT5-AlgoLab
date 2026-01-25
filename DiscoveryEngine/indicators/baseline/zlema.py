from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ZLEMA(BaseIndicator):
    @property
    def name(self):
        return "ZLEMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        lag = int((period - 1) / 2)
        data = 2 * close - np.roll(close, lag)
        return pd.Series(data).ewm(span=period, adjust=False).mean().values
