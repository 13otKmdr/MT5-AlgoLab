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
            # sliding_window_view provides an O(1) view into the arrays
            # We slice [1:] to start matching the i=period step from original logic
            high_windows = np.lib.stride_tricks.sliding_window_view(high, window_shape=period)[1:]
            low_windows = np.lib.stride_tricks.sliding_window_view(low, window_shape=period)[1:]
            
            idx_max = np.argmax(high_windows, axis=1)
            idx_min = np.argmin(low_windows, axis=1)
            
            periods_since_high = period - 1 - idx_max
            periods_since_low = period - 1 - idx_min

            aroon_up[period:] = ((period - periods_since_high) / period) * 100
            aroon_down[period:] = ((period - periods_since_low) / period) * 100
        
        return aroon_up - aroon_down
