from ..base import BaseIndicator
import numpy as np
import pandas as pd

class Stochastic(BaseIndicator):
    @property
    def name(self):
        return "Stochastic"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, k_period=14, **kwargs):
        highest_high = pd.Series(high).rolling(window=k_period).max().values
        lowest_low = pd.Series(low).rolling(window=k_period).min().values

        numerator = (close - lowest_low) * 100
        denominator = highest_high - lowest_low

        stoch_k = np.full_like(close, 50.0, dtype=np.float64)
        mask = (denominator != 0) & (~np.isnan(denominator))
        stoch_k[mask] = numerator[mask] / denominator[mask]
        stoch_k[:k_period-1] = 0.0

        return stoch_k
