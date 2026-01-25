from ..base import BaseIndicator
import numpy as np
import pandas as pd

class Aroon(BaseIndicator):
    @property
    def name(self):
        return "Aroon"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        aroon_up = np.zeros(len(high))
        aroon_down = np.zeros(len(low))
        
        for i in range(period, len(high)):
            high_window = high[i - period + 1:i + 1]
            low_window = low[i - period + 1:i + 1]
            
            periods_since_high = period - 1 - np.argmax(high_window)
            periods_since_low = period - 1 - np.argmin(low_window)
            
            aroon_up[i] = ((period - periods_since_high) / period) * 100
            aroon_down[i] = ((period - periods_since_low) / period) * 100
        
        return aroon_up - aroon_down
