from ..base import BaseIndicator
import numpy as np
import pandas as pd

class DMI(BaseIndicator):
    @property
    def name(self):
        return "DMI"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        plus_dm = np.where((high - np.roll(high, 1)) > (np.roll(low, 1) - low), 
                           np.maximum(high - np.roll(high, 1), 0), 0)
        minus_dm = np.where((np.roll(low, 1) - low) > (high - np.roll(high, 1)), 
                            np.maximum(np.roll(low, 1) - low, 0), 0)
        
        plus_di = pd.Series(plus_dm).rolling(period).mean().values
        minus_di = pd.Series(minus_dm).rolling(period).mean().values
        
        return plus_di - minus_di
