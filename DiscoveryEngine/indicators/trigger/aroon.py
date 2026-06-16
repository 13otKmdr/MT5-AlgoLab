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
        
        if len(high) > period:
            # Vectorized sliding window view over high and low prices
            high_windows = np.lib.stride_tricks.sliding_window_view(high, period)[1:]
            low_windows = np.lib.stride_tricks.sliding_window_view(low, period)[1:]
            
            # Find the indices of the max and min values in each window
            periods_since_high = period - 1 - np.argmax(high_windows, axis=1)
            periods_since_low = period - 1 - np.argmin(low_windows, axis=1)
            
            # Calculate Aroon Up and Aroon Down
            aroon_up[period:] = ((period - periods_since_high) / period) * 100
            aroon_down[period:] = ((period - periods_since_low) / period) * 100
        
        return aroon_up - aroon_down
