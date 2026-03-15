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
            # Use numpy's stride_tricks to create sliding windows without copying data
            # This is an O(N) vectorized replacement for the O(N*period) python loop
            shape = high.shape[:-1] + (high.shape[-1] - period + 1, period)
            strides_high = high.strides + (high.strides[-1],)
            strides_low = low.strides + (low.strides[-1],)
            
            windows_high = np.lib.stride_tricks.as_strided(high, shape=shape, strides=strides_high)
            windows_low = np.lib.stride_tricks.as_strided(low, shape=shape, strides=strides_low)
            
            # Find the indices of max/min values in each window
            max_idx = np.argmax(windows_high, axis=1)
            min_idx = np.argmin(windows_low, axis=1)

            # Calculate Aroon Up/Down directly and assign to the appropriate slice.
            # Original loops from `period` to `len(high) - 1`, corresponding to our max_idx/min_idx
            # starting from index 1 (the window starting at index 1 and ending at `period`).
            aroon_up[period:] = ((max_idx[1:] + 1) / period) * 100
            aroon_down[period:] = ((min_idx[1:] + 1) / period) * 100
        
        return aroon_up - aroon_down
