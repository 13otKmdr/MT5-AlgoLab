from ..base import BaseIndicator
import numpy as np
import pandas as pd

class VWMA(BaseIndicator):
    @property
    def name(self):
        return "VWMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        pv = close * volume
        vwma = pd.Series(pv).rolling(period).sum().values / pd.Series(volume).rolling(period).sum().values
        return vwma
