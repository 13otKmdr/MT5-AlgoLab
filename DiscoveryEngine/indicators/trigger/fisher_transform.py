from ..base import BaseIndicator
import numpy as np
import pandas as pd

class FisherTransform(BaseIndicator):
    @property
    def name(self):
        return "FisherTransform"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        # Calculate median price
        median = (high + low) / 2

        # Calculate highest high and lowest low over the period
        max_high = pd.Series(high).rolling(period).max().values
        min_low = pd.Series(low).rolling(period).min().values
        
        # Calculate the raw Fisher value
        # Add epsilon to avoid division by zero
        range_val = max_high - min_low + 1e-10
        value = 2 * ((median - min_low) / range_val - 0.5)

        # Handle NaNs from rolling window by filling with 0 (neutral)
        # This prevents NaN propagation in the recursive calculation
        value = np.nan_to_num(value, nan=0.0)

        # Clip value to avoid log domain errors
        # Use slightly less than 1 to avoid division by zero in log term
        value = np.clip(value, -0.999, 0.999)
        
        # Calculate the log term: ln((1+value)/(1-value))
        # This corresponds to the input signal for the smoothing filter
        log_val = np.log((1 + value) / (1 - value))

        # Vectorized calculation using pandas EWM
        # The recursive formula is: fisher[i] = 0.5 * log_val[i] + 0.5 * fisher[i-1]
        # This matches an EMA with alpha=0.5:
        # y[i] = alpha * x[i] + (1-alpha) * y[i-1]
        # Here alpha=0.5, so y[i] = 0.5 * x[i] + 0.5 * y[i-1]
        # We can use x[i] = log_val[i] directly.

        # Adjust=False ensures the recursive formula is used
        fisher = pd.Series(log_val).ewm(alpha=0.5, adjust=False).mean().values.copy()

        # Re-introduce NaNs for the initial period to match standard indicator behavior
        # (Though technically with 0-fill, we get valid 0s. Usually indicators return NaN until valid)
        # However, the original implementation returned 0s (implied) but failed due to NaN propagation.
        # Let's align with the rolling window: first period-1 values should be NaN.
        fisher[:period-1] = np.nan
        
        return fisher
