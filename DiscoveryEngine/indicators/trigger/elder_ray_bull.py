from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ElderRayBull(BaseIndicator):
    @property
    def name(self):
        return "ElderRayBull"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=13, **kwargs):
        ema = pd.Series(close).ewm(span=period, adjust=False).mean().values
        return high - ema
