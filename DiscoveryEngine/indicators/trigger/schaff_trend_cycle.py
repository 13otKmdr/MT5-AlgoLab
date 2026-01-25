from ..base import BaseIndicator
import numpy as np
import pandas as pd

class SchaffTrendCycle(BaseIndicator):
    @property
    def name(self):
        return "SchaffTrendCycle"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, fast=23, slow=50, **kwargs):
        # Calculate MACD
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd = ema_fast - ema_slow
        
        # Stochastic of MACD (Vectorized)
        def stoch_rsi(data, period):
            s = pd.Series(data)
            min_val = s.rolling(window=period).min().values
            max_val = s.rolling(window=period).max().values

            numerator = (data - min_val) * 100
            denominator = max_val - min_val

            result = np.full_like(data, 50.0, dtype=np.float64)
            mask = (denominator != 0) & (~np.isnan(denominator))
            result[mask] = numerator[mask] / denominator[mask]

            if len(result) > period:
                result[:period] = 0.0
            return result
        
        stc1 = stoch_rsi(macd, period)
        stc = pd.Series(stc1).ewm(span=3, adjust=False).mean().values
        stc2 = stoch_rsi(stc, period)
        result = pd.Series(stc2).ewm(span=3, adjust=False).mean().values
        
        # Normalize to -50 to 50
        return result - 50
