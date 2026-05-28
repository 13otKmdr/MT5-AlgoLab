from ..base import BaseIndicator
import numpy as np


class ATRKijunSen(BaseIndicator):
    """
    ATR Kijun-Sen volatility indicator.

    A modified Kijun-Sen (Base Line) from Ichimoku that incorporates ATR
    (Average True Range) for volatility adjustment.

    The indicator calculates modified high values by subtracting a multiple
    of ATR from the high prices, then finds the highest modified high over
    a specified period. This creates a dynamic support level that adjusts
    for market volatility.

    Parameters
    ----------
    length : int, default=26
        Main length parameter (not directly used in calculation)
    atr_period : int, default=5
        ATR period for volatility calculation
    hhv_period : int, default=10
        Period for finding highest modified high
    multiplier : float, default=2.5
        ATR multiplier for modifying high values

    Notes
    -----
    Modified High = High - (multiplier * ATR)
    The indicator updates when:
    - Close > Highest Modified High AND Close > Previous Close
    Otherwise, it holds the previous value.
    """

    @property
    def name(self):
        return "ATRKijunSen"

    @property
    def type(self):
        return "volatility"

    def calculate(
        self,
        open_p,
        high,
        low,
        close,
        volume,
        length=26,
        atr_period=5,
        hhv_period=10,
        multiplier=2.5,
        **kwargs
    ):
        """
        Calculate ATR Kijun-Sen indicator.

        Parameters
        ----------
        open_p : np.ndarray
            Open prices (not used in calculation)
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        volume : np.ndarray
            Volume (not used in calculation)
        length : int, default=26
            Length parameter (for reference)
        atr_period : int, default=5
            ATR period
        hhv_period : int, default=10
            Period for highest modified high
        multiplier : float, default=2.5
            ATR multiplier

        Returns
        -------
        np.ndarray
            ATR Kijun-Sen values
        """
        result = np.full_like(close, np.nan, dtype=np.float64)

        if len(close) < hhv_period + atr_period + 1:
            # For insufficient data, use close prices
            return close

        # Calculate ATR
        atr = np.full_like(close, np.nan, dtype=np.float64)
        if len(close) > atr_period + 1:
            # True Range calculation
            high_close_prev = np.maximum(high[1:], close[:-1])
            low_close_prev = np.minimum(low[1:], close[:-1])
            tr = high_close_prev - low_close_prev

            # First ATR value
            first_atr = np.mean(tr[:atr_period])
            atr[atr_period] = first_atr

            # Subsequent ATR values (Wilder's smoothing)
            for i in range(atr_period + 1, len(close)):
                tr_idx = i - 1
                atr[i] = (
                    atr[i - 1] + (tr[tr_idx] - tr[tr_idx - atr_period]) / atr_period
                )

        # Vectorized calculation of highest modified high
        import pandas as pd

        # Calculate modified highs for all indices
        modified_highs = high - multiplier * atr

        # Calculate the highest modified high over the hhv_period
        # Shift by 0 because it includes the current period in the loop above: (i - j >= 0 where j in range(hhv_period))
        highest_modified_highs = (
            pd.Series(modified_highs)
            .rolling(window=hhv_period, min_periods=1)
            .max()
            .values
        )

        # Initialize result with close prices for first 16 values
        result[: min(16, len(close))] = close[: min(16, len(close))]

        # Update condition
        # result[i] updates to highest_modified_highs[i] IF:
        # close[i] > highest_modified_highs[i] AND close[i] > close[i-1]
        # otherwise result[i] = result[i-1]

        condition = (close > highest_modified_highs) & (close > np.roll(close, 1))
        # Mask the first hhv_period elements since the loop starts at hhv_period
        condition[:hhv_period] = False

        # Where condition is true, use highest_modified_highs, else np.nan

        # Use forward fill to propagate the previous values where the condition is false
        # We start the forward fill with the initial values from result array

        # First, create an array that has the initial values up to hhv_period
        # For values after hhv_period, if condition is true, it has the new value, otherwise NaN
        combined = np.where(condition, highest_modified_highs, np.nan)
        combined[:hhv_period] = result[:hhv_period]

        # Forward fill the NaNs
        result = pd.Series(combined).ffill().values

        return result
