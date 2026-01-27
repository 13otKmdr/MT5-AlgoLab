from ..base import BaseIndicator
import numpy as np

class OBV(BaseIndicator):
    @property
    def name(self):
        return "OBV"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, **kwargs):
        direction = np.sign(np.diff(close, prepend=close[0]))
        return np.cumsum(direction * volume)
