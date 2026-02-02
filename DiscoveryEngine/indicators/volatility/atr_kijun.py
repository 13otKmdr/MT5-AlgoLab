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
                atr[i] = atr[i - 1] + (tr[tr_idx] - tr[tr_idx - atr_period]) / atr_period

        # Initialize result with close prices for first few values
        for i in range(min(16, len(close))):
            result[i] = close[i]

        # Calculate indicator values
        for i in range(hhv_period, len(close)):
            # Calculate modified high values
            modified_highs = []
            for j in range(hhv_period):
                if i - j >= 0 and not np.isnan(atr[i - j]):
                    modified_high = high[i - j] - multiplier * atr[i - j]
                    modified_highs.append(modified_high)

            if modified_highs:
                highest_modified_high = np.max(modified_highs)

                # Update condition
                if close[i] > highest_modified_high and close[i] > close[i - 1]:
                    result[i] = highest_modified_high
                else:
                    result[i] = result[i - 1]

        return result
