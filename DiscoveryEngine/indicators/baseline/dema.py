from ..base import BaseIndicator
import numpy as np
import pandas as pd

class DEMA(BaseIndicator):
    @property
    def name(self):
        return "DEMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        ema1 = pd.Series(close).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        return 2 * ema1 - ema2
