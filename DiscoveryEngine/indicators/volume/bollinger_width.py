from ..base import BaseIndicator
import numpy as np
import pandas as pd
from ..library import IndicatorLibrary


class BollingerWidth(BaseIndicator):
    @property
    def name(self):
        return "BollingerWidth"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=20, std_dev=2.0, **kwargs):
        sma = pd.Series(close).rolling(period).mean().values
        std = pd.Series(close).rolling(period).std().values
        upper = sma + (std_dev * std)
        lower = sma - (std_dev * std)
        
        mask = sma != 0
        width = np.zeros_like(close)
        width[mask] = (upper[mask] - lower[mask]) / sma[mask] * 100
        return width
