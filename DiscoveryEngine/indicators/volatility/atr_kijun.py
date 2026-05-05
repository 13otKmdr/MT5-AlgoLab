from ..base import BaseIndicator
import numpy as np
import pandas as pd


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

    def calculate(self, open_p, high, low, close, volume, length=26,
                  atr_period=5, hhv_period=10, multiplier=2.5, **kwargs):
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
            return close.copy()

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
                diff = tr[tr_idx] - tr[tr_idx - atr_period]
                atr[i] = atr[i - 1] + diff / atr_period

        # Initialize result with close prices for first few values
        init_len = min(16, len(close))
        result[:init_len] = close[:init_len]

        # Vectorized calculation for modified highs
        modified_highs = high - multiplier * atr

        # Calculate highest modified high over hhv_period
        hhv = pd.Series(modified_highs).rolling(
            window=hhv_period, min_periods=1
        ).max().values

        # Update condition: Close > HHV AND Close > Previous Close
        close_prev = np.roll(close, 1)
        close_prev[0] = np.nan
        condition = (close > hhv) & (close > close_prev)

        # Valid condition for ffill path dependency
        valid_max = ~np.isnan(hhv)
        update_vals = np.where(condition & valid_max, hhv, np.nan)

        # Original loop started updating from hhv_period
        # Seed the first hhv_period values so they ffill properly
        update_vals[:hhv_period] = result[:hhv_period]

        # Forward fill the results (holds previous value if condition fails)
        result = pd.Series(update_vals).ffill().values

        return result
