from ..base import BaseIndicator
import numpy as np
import pandas as pd

class FisherTransform(BaseIndicator):
    @property
    def name(self):
        return "FisherTransform"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        median = (high + low) / 2
        max_high = pd.Series(high).rolling(period).max().values
        min_low = pd.Series(low).rolling(period).min().values
        
        value = 2 * ((median - min_low) / (max_high - min_low + 1e-10) - 0.5)
        value = np.clip(value, -0.999, 0.999)
        
        fisher = np.zeros(len(high))
        for i in range(1, len(high)):
            fisher[i] = 0.5 * np.log((1 + value[i]) / (1 - value[i])) + 0.5 * fisher[i-1]
        
        return fisher
