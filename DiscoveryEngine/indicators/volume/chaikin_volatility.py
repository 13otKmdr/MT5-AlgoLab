from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ChaikinVolatility(BaseIndicator):
    @property
    def name(self):
        return "ChaikinVolatility"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        hl_diff = high - low
        ema = pd.Series(hl_diff).ewm(span=period, adjust=False).mean().values

        # Optimized implementation using vectorization
        shifted_ema = np.roll(ema, period)

        # Calculate percentage change: ((EMA - EMA_prev) / EMA_prev) * 100
        # Use np.errstate to suppress division by zero warnings
        with np.errstate(divide='ignore', invalid='ignore'):
            cv = ((ema - shifted_ema) / shifted_ema) * 100

        # Handle division by zero (inf/nan) and replace with 0
        cv[~np.isfinite(cv)] = 0

        # Mask the first 'period' elements as they are invalid due to roll wrap-around
        # and lack of historical data
        cv[:period] = 0

        return cv
