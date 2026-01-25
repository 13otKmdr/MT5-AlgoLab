from ..base import BaseIndicator
import numpy as np
import pandas as pd

class MFI(BaseIndicator):
    @property
    def name(self):
        return "MFI"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        typical_price = (high + low + close) / 3
        money_flow = typical_price * volume
        
        delta = np.diff(typical_price, prepend=typical_price[0])
        positive_flow = np.where(delta > 0, money_flow, 0)
        negative_flow = np.where(delta < 0, money_flow, 0)
        
        positive_mf = pd.Series(positive_flow).rolling(period).sum().values
        negative_mf = pd.Series(negative_flow).rolling(period).sum().values
        
        mfi = 100 - (100 / (1 + positive_mf / (negative_mf + 1e-10)))
        return mfi
