from ..base import BaseIndicator
import numpy as np
import pandas as pd

class MassIndex(BaseIndicator):
    @property
    def name(self):
        return "MassIndex"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=25, **kwargs):
        hl_range = high - low
        ema9 = pd.Series(hl_range).ewm(span=9, adjust=False).mean().values
        ema9_ema9 = pd.Series(ema9).ewm(span=9, adjust=False).mean().values
        
        # Avoid division by zero
        ratio = np.divide(ema9, ema9_ema9, out=np.zeros_like(ema9), where=ema9_ema9!=0)
        
        return pd.Series(ratio).rolling(period).sum().values
