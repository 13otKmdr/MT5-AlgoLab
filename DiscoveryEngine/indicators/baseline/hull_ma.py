from ..base import BaseIndicator
import numpy as np
import pandas as pd

class HullMA(BaseIndicator):
    @property
    def name(self):
        return "HullMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        half_period = int(period / 2)
        sqrt_period = int(np.sqrt(period))
        
        wma_half = pd.Series(close).rolling(half_period).apply(
            lambda x: np.dot(x, np.arange(1, half_period + 1)) / np.arange(1, half_period + 1).sum()
        ).values
        wma_full = pd.Series(close).rolling(period).apply(
            lambda x: np.dot(x, np.arange(1, period + 1)) / np.arange(1, period + 1).sum()
        ).values
        
        raw_hma = 2 * wma_half - wma_full
        hma = pd.Series(raw_hma).rolling(sqrt_period).apply(
            lambda x: np.dot(x, np.arange(1, sqrt_period + 1)) / np.arange(1, sqrt_period + 1).sum()
        ).values
        return hma
# Optimized HullMA calculation
