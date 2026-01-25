from ..base import BaseIndicator
import numpy as np
import pandas as pd

class WilliamsR(BaseIndicator):
    @property
    def name(self):
        return "WilliamsR"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        highest_high = pd.Series(high).rolling(window=period).max().values
        lowest_low = pd.Series(low).rolling(window=period).min().values

        numerator = (highest_high - close) * -100
        denominator = highest_high - lowest_low

        williams = np.full_like(close, -50.0, dtype=np.float64)
        mask = (denominator != 0) & (~np.isnan(denominator))
        williams[mask] = numerator[mask] / denominator[mask]
        williams[:period-1] = 0.0

        return williams
