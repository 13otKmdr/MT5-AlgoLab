from ..base import BaseIndicator
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

class CCI(BaseIndicator):
    @property
    def name(self):
        return "CCI"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        # Calculate typical price
        typical_price = (high + low + close) / 3

        # Calculate Simple Moving Average (SMA) of typical price
        # .values converts it to a numpy array
        sma = pd.Series(typical_price).rolling(window=period).mean().values
        
        # Ensure typical_price is a numpy array for efficient operations
        typical_price = np.asarray(typical_price)

        cci = np.zeros(len(close))

        # Return early if not enough data
        if len(close) < period:
            return cci

        # --- Vectorized Mean Deviation Calculation ---

        # Create sliding windows view: shape (N - period + 1, period)
        # This is efficient (view, not copy)
        windows = sliding_window_view(typical_price, window_shape=period)

        # Get the corresponding SMA values for the valid windows
        # SMA is valid from index (period - 1)
        sma_valid = sma[period - 1:]

        # Calculate Absolute Deviation: |window_values - current_sma|
        # Broadcasting: windows (N', P) - sma_valid (N', 1)
        abs_diff = np.abs(windows - sma_valid[:, None])

        # Mean Deviation across the window (axis 1)
        mean_dev = np.mean(abs_diff, axis=1)

        # --- CCI Calculation ---

        numerator = typical_price[period - 1:] - sma_valid
        denominator = 0.015 * mean_dev

        # Safe division (handle division by zero where mean_dev == 0)
        with np.errstate(divide='ignore', invalid='ignore'):
            result_valid = np.divide(numerator, denominator, out=np.zeros_like(numerator), where=mean_dev != 0)

        # Assign calculated values to the correct positions in the result array
        cci[period - 1:] = result_valid

        return cci
