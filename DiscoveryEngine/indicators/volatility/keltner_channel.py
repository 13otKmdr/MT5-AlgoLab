from ..base import BaseIndicator
import numpy as np

class KeltnerChannel(BaseIndicator):
    """
    Keltner Channel volatility indicator.

    A volatility-based indicator that consists of three lines:
    - Middle Line: EMA of close prices
    - Upper Band: EMA + (multiplier * ATR)
    - Lower Band: EMA - (multiplier * ATR)

    The channel expands and contracts based on market volatility (ATR).
    When price breaks through the upper or lower band, it may indicate
    a trend continuation or reversal.

    Parameters
    ----------
    ema_period : int, default=20
        Period for EMA calculation
    atr_period : int, default=10
        Period for ATR calculation
    multiplier : float, default=2.0
        ATR multiplier for band width

    Notes
    -----
    This implementation returns the middle line (EMA). The upper and lower
    bands can be calculated as:
        Upper = EMA + (multiplier * ATR)
        Lower = EMA - (multiplier * ATR)
    """

    @property
    def name(self):
        return "KeltnerChannel"

    @property
    def type(self):
        return "volatility"

    def calculate(self, open_p, high, low, close, volume, ema_period=20, atr_period=10, multiplier=2.0, **kwargs):
        """
        Calculate Keltner Channel indicator.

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
        ema_period : int, default=20
            EMA period
        atr_period : int, default=10
            ATR period
        multiplier : float, default=2.0
            ATR multiplier

        Returns
        -------
        np.ndarray
            Keltner Channel middle line (EMA values)
        """
        result = np.full_like(close, np.nan, dtype=np.float64)

        if len(close) < ema_period + 1:
            return result

        # Calculate EMA using exponential smoothing
        alpha = 2.0 / (ema_period + 1)
        ema = np.full_like(close, np.nan, dtype=np.float64)
        ema[ema_period - 1] = np.mean(close[:ema_period])

        for i in range(ema_period, len(close)):
            ema[i] = alpha * close[i] + (1 - alpha) * ema[i - 1]

        result = ema
        return result
