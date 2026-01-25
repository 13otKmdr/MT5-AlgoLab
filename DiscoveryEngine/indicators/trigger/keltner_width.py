from ..base import BaseIndicator
import numpy as np
import pandas as pd
from ..library import IndicatorLibrary

class KeltnerWidth(BaseIndicator):
    @property
    def name(self):
        return "KeltnerWidth"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        ema = pd.Series(close).ewm(span=period, adjust=False).mean().values
        atr = IndicatorLibrary.atr(high, low, close, period)
        upper = ema + (2 * atr)
        lower = ema - (2 * atr)
        return (upper - lower) / ema * 100
