from ..base import BaseIndicator
import numpy as np
import pandas as pd

class UlcerIndex(BaseIndicator):
    @property
    def name(self):
        return "UlcerIndex"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        max_price = pd.Series(close).rolling(period).max().values
        drawdown = ((close - max_price) / max_price) * 100
        return np.sqrt(pd.Series(drawdown ** 2).rolling(period).mean().values)
