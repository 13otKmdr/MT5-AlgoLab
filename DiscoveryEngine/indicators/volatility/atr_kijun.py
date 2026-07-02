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
        result = np.full_like(close, np.nan, dtype=np.float64)

        if len(close) < hhv_period + atr_period + 1:
            # For insufficient data, use close prices
            return close

        # Calculate ATR
        atr = np.full_like(close, np.nan, dtype=np.float64)

        # True Range calculation
        high_close_prev = np.maximum(high[1:], close[:-1])
        low_close_prev = np.minimum(low[1:], close[:-1])
        tr = high_close_prev - low_close_prev

        # Calculate SMA of TR using pandas rolling (shifted by 1 to align correctly)
        sma_tr = pd.Series(tr).rolling(window=atr_period).mean().values
        atr[1:] = sma_tr

        # Initialize result with close prices for first few values
        for i in range(min(16, len(close))):
            result[i] = close[i]

        # Vectorized modified high calculation
        mod_high = high - multiplier * atr
        highest_modified_high = pd.Series(mod_high).rolling(window=hhv_period, min_periods=1).max().values

        # Vectorized condition components
        cond1 = close > highest_modified_high
        cond2 = np.zeros_like(close, dtype=bool)
        cond2[1:] = close[1:] > close[:-1]
        update_cond = cond1 & cond2

        # Calculate indicator values
        for i in range(hhv_period, len(close)):
            if not np.isnan(highest_modified_high[i]):
                if update_cond[i]:
                    result[i] = highest_modified_high[i]
                else:
                    result[i] = result[i - 1]

        return result
