from ..base import BaseIndicator
import numpy as np
import pandas as pd

class Vortex(BaseIndicator):
    @property
    def name(self):
        return "Vortex"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        vm_plus = np.abs(high - np.roll(low, 1))
        vm_minus = np.abs(low - np.roll(high, 1))
        tr = np.maximum(high - low, np.maximum(np.abs(high - np.roll(close, 1)), np.abs(low - np.roll(close, 1))))
        
        vi_plus = pd.Series(vm_plus).rolling(period).sum().values / pd.Series(tr).rolling(period).sum().values
        vi_minus = pd.Series(vm_minus).rolling(period).sum().values / pd.Series(tr).rolling(period).sum().values
        
        return vi_plus - vi_minus
