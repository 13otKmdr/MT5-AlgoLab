from ..base import BaseIndicator
import numpy as np
import pandas as pd

class AwesomeOscillator(BaseIndicator):
    @property
    def name(self):
        return "AwesomeOscillator"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, **kwargs):
        median = (high + low) / 2
        sma5 = pd.Series(median).rolling(5).mean().values
        sma34 = pd.Series(median).rolling(34).mean().values
        return sma5 - sma34
