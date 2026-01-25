from ..base import BaseIndicator
import numpy as np
import pandas as pd

class VolumeOscillator(BaseIndicator):
    @property
    def name(self):
        return "VolumeOscillator"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, fast=5, slow=10, **kwargs):
        ema_fast = pd.Series(volume).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(volume).ewm(span=slow, adjust=False).mean().values
        # Safe division
        mask = ema_slow != 0
        vo = np.zeros_like(volume)
        vo[mask] = ((ema_fast[mask] - ema_slow[mask]) / ema_slow[mask]) * 100
        return vo
