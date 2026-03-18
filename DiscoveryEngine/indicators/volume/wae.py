from ..base import BaseIndicator
import numpy as np
import pandas as pd

class WAE(BaseIndicator):
    @property
    def name(self):
        return "WAE"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume,  sensitivity=150, fast=20, slow=40, channel=20, mult=2.0, **kwargs):
        # Explosion calc (MACD based)
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd = ema_fast - ema_slow
        
        # Dead zone (Bollinger Band based)
        std = pd.Series(close).rolling(channel).std().values
        dead_zone = mult * std
        
        # Trend
        trend = macd - np.roll(macd, 1)
        trend[np.isnan(trend)] = 0
        
        # Simplified Explosion Signal
        explosion = np.where(
            np.abs(trend * sensitivity) > dead_zone,
            trend * sensitivity,
            0
        )

        # Match original initialization where index 0 is 0
        if len(explosion) > 0:
            explosion[0] = 0

        return explosion
