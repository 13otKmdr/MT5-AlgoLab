from ..base import BaseIndicator
import numpy as np
import pandas as pd

class PPO(BaseIndicator):
    @property
    def name(self):
        return "PPO"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, fast=12, slow=26, **kwargs):
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        return ((ema_fast - ema_slow) / ema_slow) * 100
