from ..base import BaseIndicator
import numpy as np
import pandas as pd

class CMF(BaseIndicator):
    @property
    def name(self):
        return "CMF"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        mf_multiplier = ((close - low) - (high - close)) / (high - low + 1e-10)
        mf_volume = mf_multiplier * volume
        return pd.Series(mf_volume).rolling(period).sum().values / pd.Series(volume).rolling(period).sum().values * 100
