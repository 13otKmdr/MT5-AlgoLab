from ..base import BaseIndicator
import numpy as np
import pandas as pd

class Stiffness(BaseIndicator):
    """
    Stiffness indicator.

    Measures market stiffness by comparing price to MA-StdDev bands.
    High values indicate price is above bands, low values indicate below bands.
    """
    @property
    def name(self):
        return "STIFFNESS"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume,
                  period1=100, method1=0, period3=60, period2=3, method2=0, **kwargs):
        """
        Calculate Stiffness indicator.

        Args:
            period1: MA period for band calculation (default: 100)
            method1: MA method 0=SMA, 1=EMA (default: 0)
            period3: Summation period (default: 60)
            period2: Signal line period (default: 3)
            method2: Signal MA method 0=SMA, 1=EMA (default: 0)

        Returns:
            numpy array of stiffness values
        """
        if len(close) < max(period1, period3):
            return np.full(len(close), np.nan)

        # Calculate MA
        if method1 == 0:  # SMA
            ma = pd.Series(close).rolling(window=period1, min_periods=1).mean().values
        else:  # EMA
            ma = pd.Series(close).ewm(span=period1, adjust=False).mean().values

        # Calculate standard deviation
        std = pd.Series(close).rolling(window=period1, min_periods=1).std().values

        # Calculate threshold
        threshold = ma - 0.2 * std

        # Create binary series (1 if close > threshold, else 0)
        binary = np.where(close > threshold, 1, 0)

        # Calculate rolling sum of binary values
        rolling_sum = pd.Series(binary).rolling(window=period3, min_periods=1).sum().values

        # Calculate stiffness
        stiffness = rolling_sum * period1 / period3

        # Calculate signal line
        if method2 == 0:  # SMA
            signal = pd.Series(stiffness).rolling(window=period2, min_periods=1).mean().values
        else:  # EMA
            signal = pd.Series(stiffness).ewm(span=period2, adjust=False).mean().values

        # Set values to NaN until we have enough data
        min_period = max(period1, period3)
        result = np.full(len(close), np.nan)
        result[min_period-1:] = stiffness[min_period-1:]

        return result
