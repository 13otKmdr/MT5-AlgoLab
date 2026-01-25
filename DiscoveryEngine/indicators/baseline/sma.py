from ..base import BaseIndicator
import numpy as np
import pandas as pd

class SMA(BaseIndicator):
    @property
    def name(self):
        return "SMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        return pd.Series(close).rolling(window=period).mean().values
