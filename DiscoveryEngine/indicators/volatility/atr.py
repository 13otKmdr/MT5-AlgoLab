from ..base import BaseIndicator
import numpy as np


class ATR(BaseIndicator):
    """
    Average True Range (ATR) volatility indicator.

    Measures market volatility by calculating the average of true ranges
    over a specified period. ATR does not indicate price direction, only
    volatility magnitude.

    Parameters
    ----------
    period : int, default=14
        Number of periods for ATR calculation

    Notes
    -----
    True Range (TR) is calculated as:
    TR = max(high[i], close[i-1]) - min(low[i], close[i-1])

    ATR uses Wilder's smoothing method (exponential moving average):
    ATR[0] = mean(TR[0:period])
    ATR[i] = ATR[i-1] + (TR[i] - TR[i-period]) / period
    """

    @property
    def name(self):
        return "ATR"

    @property
    def type(self):
        return "volatility"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        """
        Calculate ATR indicator.

        Parameters
        ----------
        open_p : np.ndarray
            Open prices (not used in ATR calculation)
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        volume : np.ndarray
            Volume (not used in ATR calculation)
        period : int, default=14
            ATR period

        Returns
        -------
        np.ndarray
            ATR values with same shape as input
        """
        result = np.full_like(close, np.nan, dtype=np.float64)

        if len(close) < period + 1:
            return result

        # Calculate True Range
        # TR = max(high[i], close[i-1]) - min(low[i], close[i-1])
        high_close_prev = np.maximum(high[1:], close[:-1])
        low_close_prev = np.minimum(low[1:], close[:-1])
        tr = high_close_prev - low_close_prev

        # First ATR value: simple average of first 'period' TR values
        # Note: tr has length len(close)-1, so we need tr[0:period]
        first_atr = np.mean(tr[:period])
        result[period] = first_atr

        # Subsequent values: Wilder's smoothing
        # ATR[i] = ATR[i-1] + (TR[i] - TR[i-period]) / period
        for i in range(period + 1, len(close)):
            tr_idx = i - 1  # Adjust for tr being offset by 1
            result[i] = result[i - 1] + (tr[tr_idx] - tr[tr_idx - period]) / period

        return result
