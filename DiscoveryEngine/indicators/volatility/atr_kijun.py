import numpy as np
import pandas as pd
from ..base import BaseIndicator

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

    def calculate(self, open_p, high, low, close, volume, length=26, atr_period=5, hhv_period=10, multiplier=2.5, **kwargs):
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
        if len(close) < hhv_period + atr_period + 1:
            # For insufficient data, use close prices
            return close

        # Calculate True Range
        high_close_prev = np.maximum(high[1:], close[:-1])
        low_close_prev = np.minimum(low[1:], close[:-1])
        tr = high_close_prev - low_close_prev

        # Calculate ATR (Wilder's smoothing approximated as SMA in original code)
        atr = np.full_like(close, np.nan, dtype=np.float64)
        sma_tr = pd.Series(tr).rolling(window=atr_period).mean().values
        atr[atr_period:] = sma_tr[atr_period-1:]

        # Vectorized Modified High array calculation
        modified_highs = high - multiplier * atr

        # Vectorized Highest Modified High using rolling max
        highest_mod_high = pd.Series(modified_highs).rolling(window=hhv_period, min_periods=1).max().values

        # Vectorized state update
        close_prev = np.roll(close, 1)
        close_prev[0] = np.nan
        condition = (close > highest_mod_high) & (close > close_prev)

        # Vectorize state update
        # 1. Initialize values to set with NaN
        values_to_set = np.full_like(close, np.nan)

        # 2. Set initial values from close
        values_to_set[:min(16, len(close))] = close[:min(16, len(close))]

        # 3. Where condition is true (starting from hhv_period), set to highest_mod_high
        valid_idx = np.arange(hhv_period, len(close))
        cond_valid = condition[valid_idx]

        # We only overwrite with highest_mod_high when condition is true
        # When condition is false, we want it to be NaN so it can be forward-filled
        # Note: If it was originally set to close in step 2 (because i < 16) and condition is false,
        # it should actually be OVERWRITTEN with the forward-filled value!
        # The original code: else: result[i] = result[i-1]
        # So for i >= hhv_period, we completely ignore the initial close assignment if condition is false.
        # This means we must CLEAR the initial assignment for i >= hhv_period before forward-filling.

        values_to_set[hhv_period:] = np.nan
        values_to_set[valid_idx] = np.where(cond_valid, highest_mod_high[valid_idx], np.nan)

        result = pd.Series(values_to_set).ffill().values

        return result
