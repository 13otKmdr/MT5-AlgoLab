from ..base import BaseIndicator
import numpy as np
import pandas as pd

class WilliamVixFix(BaseIndicator):
    """
    William Vix Fix indicator.

    A volatility indicator that mimics the VIX pattern for detecting market fear.
    Calculates the percentage decline from the highest close over a period.
    """
    @property
    def name(self):
        return "WILLIAM_VIX_FIX"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=22, **kwargs):
        """
        Calculate William Vix Fix.

        Formula: 100 * (Max(Close, period) - Low) / Max(Close, period)

        Args:
            period: Lookback period for highest close (default: 22)

        Returns:
            numpy array of Vix Fix values
        """
        if len(close) < period:
            return np.full(len(close), np.nan)

        # Calculate rolling maximum of close prices
        max_close = pd.Series(close).rolling(window=period, min_periods=1).max().values

        # Calculate Vix Fix
        vix_fix = np.where(
            max_close > 0,
            100 * (max_close - low) / max_close,
            0
        )

        # Set values to NaN until we have enough data
        result = np.full(len(close), np.nan)
        result[period-1:] = vix_fix[period-1:]

        return result
