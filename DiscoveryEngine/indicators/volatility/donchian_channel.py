from ..base import BaseIndicator
import numpy as np
import pandas as pd

class DonchianChannel(BaseIndicator):
    """
    Donchian Channel volatility indicator.

    A trend-following indicator that consists of three lines:
    - Upper Channel: Highest high over the period
    - Lower Channel: Lowest low over the period
    - Middle Channel: (Upper + Lower) / 2

    The Donchian Channel is used to identify trends and potential breakouts.
    When price breaks above the upper channel, it may signal a bullish trend.
    When price breaks below the lower channel, it may signal a bearish trend.

    Parameters
    ----------
    period : int, default=20
        Number of periods for channel calculation

    Notes
    -----
    This implementation returns the middle line. The upper and lower channels
    can be calculated as:
        Upper = max(high, period)
        Lower = min(low, period)
        Middle = (Upper + Lower) / 2
    """

    @property
    def name(self):
        return "DonchianChannel"

    @property
    def type(self):
        return "volatility"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        """
        Calculate Donchian Channel indicator.

        Parameters
        ----------
        open_p : np.ndarray
            Open prices (not used in calculation)
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices (not used directly, but shape is preserved)
        volume : np.ndarray
            Volume (not used in calculation)
        period : int, default=20
            Channel period

        Returns
        -------
        np.ndarray
            Donchian Channel middle line values
        """
        result = np.full_like(close, np.nan, dtype=np.float64)

        if len(close) < period:
            return result

        # Calculate upper and lower channels using vectorized pandas operations
        # rolling min_periods is set to period to only produce values after the warmup period
        upper = pd.Series(high).rolling(window=period, min_periods=period).max().values
        lower = pd.Series(low).rolling(window=period, min_periods=period).min().values

        # Middle channel
        result = (upper + lower) / 2.0

        # Explicitly ensure NaN logic matches numpy logic for empty values
        # By default rolling with min_periods=period will produce NaNs for the first (period-1) elements
        # However, it will return np.nan as floats. We preserve the original length and return.
        return result
