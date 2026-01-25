from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ImpulseMACD(BaseIndicator):
    @property
    def name(self):
        return "ImpulseMACD"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, fast=12, slow=26, signal=9, **kwargs):
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd_line = ema_fast - ema_slow
        signal_line = pd.Series(macd_line).ewm(span=signal, adjust=False).mean().values
        return macd_line - signal_line
