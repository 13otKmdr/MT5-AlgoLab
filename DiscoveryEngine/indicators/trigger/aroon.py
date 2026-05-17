from ..base import BaseIndicator
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

class Aroon(BaseIndicator):
    @property
    def name(self):
        return "Aroon"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        aroon_up = np.zeros(len(high), dtype=np.float64)
        aroon_down = np.zeros(len(low), dtype=np.float64)
        
        if len(high) <= period:
            return aroon_up - aroon_down
            
        # Vectorized calculation using sliding windows
        hw = sliding_window_view(high, period)[1:]
        lw = sliding_window_view(low, period)[1:]

        # In the original loop, high_window = high[i - period + 1:i + 1]
        # np.argmax returns the index of the first occurrence of the max value.
        periods_since_high = period - 1 - np.argmax(hw, axis=1)
        periods_since_low = period - 1 - np.argmin(lw, axis=1)

        aroon_up[period:] = ((period - periods_since_high) / period) * 100
        aroon_down[period:] = ((period - periods_since_low) / period) * 100
        
        return aroon_up - aroon_down
