from ..base import BaseIndicator
import numpy as np
import pandas as pd

class QQE(BaseIndicator):
    @property
    def name(self):
        return "QQE"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=5, **kwargs):
        delta = np.diff(close, prepend=close[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        
        avg_gain = pd.Series(gain).rolling(window=period).mean().values
        avg_loss = pd.Series(loss).rolling(window=period).mean().values
        
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        return pd.Series(rsi).ewm(span=period, adjust=False).mean().values
