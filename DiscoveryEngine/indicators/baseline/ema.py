from ..base import BaseIndicator
import numpy as np
import pandas as pd

class EMA(BaseIndicator):
    @property
    def name(self):
        return "EMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        return pd.Series(close).ewm(span=period, adjust=False).mean().values
