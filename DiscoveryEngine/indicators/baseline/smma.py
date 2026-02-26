from ..base import BaseIndicator
import numpy as np
import pandas as pd

class SMMA(BaseIndicator):
    @property
    def name(self):
        return "SMMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        # Handle insufficient data
        if len(close) < period:
            return np.zeros_like(close)

        # The SMMA is initialized with the Simple Moving Average (SMA) of the first 'period' elements
        initial_sma = np.mean(close[:period])

        # SMMA formula: SMMA[i] = (SMMA[i-1] * (period - 1) + close[i]) / period
        # This is equivalent to an Exponential Moving Average (EMA) with alpha = 1 / period.
        # However, we must ensure the initialization matches exactly.
        # ewm(adjust=False) uses the first element of the input as the starting value (y[0] = x[0]).
        # So we construct an input array where the first element is the initial SMA.
        ewm_input = np.concatenate(([initial_sma], close[period:]))

        # Apply EWM
        ewm_output = pd.Series(ewm_input).ewm(alpha=1/period, adjust=False).mean().values

        # Map back to result array
        # ewm_output[0] corresponds to index period-1
        result = np.zeros_like(close)
        result[period-1:] = ewm_output

        return result
