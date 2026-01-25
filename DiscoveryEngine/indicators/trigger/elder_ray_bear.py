from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ElderRayBear(BaseIndicator):
    @property
    def name(self):
        return "ElderRayBear"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=13, **kwargs):
        ema = pd.Series(close).ewm(span=period, adjust=False).mean().values
        return low - ema
