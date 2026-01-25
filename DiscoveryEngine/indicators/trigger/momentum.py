from ..base import BaseIndicator
import numpy as np

class Momentum(BaseIndicator):
    @property
    def name(self):
        return "Momentum"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        mom = np.zeros(len(close))
        for i in range(period, len(close)):
            mom[i] = close[i] - close[i - period]
        return mom
