from ..base import BaseIndicator
import numpy as np


class PMO(BaseIndicator):
    """
    Price Momentum Oscillator

    The Price Momentum Oscillator (PMO) is a momentum indicator that measures
    the rate of change of price with double smoothing. It provides clear
    buy/sell signals and is less choppy than single-smoothed oscillators.

    Algorithm:
    - Raw ROC = (Close[i] / Close[i+1] - 1) * 100
    - Smoothed1 = EMA-like smoothing: (Raw - Smoothed1_prev) * mult1 + Smoothed1_prev
    - Raw2 = Smoothed1 * 10
    - Smoothed2 = EMA-like smoothing: (Raw2 - Smoothed2_prev) * mult2 + Smoothed2_prev
    - Signal = SMA(Smoothed2, Period)

    Parameters:
    - ema_short: First smoothing period (default: 35)
    - ema_long: Second smoothing period (default: 20)
    - signal_period: Signal line smoothing period (default: 10)

    Reference: Gehtsoft USA LLC implementation
    """

    @property
    def name(self):
        return "PMO"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, ema_short=35, ema_long=20, signal_period=10, **kwargs):
        """
        Calculate Price Momentum Oscillator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            ema_short: First smoothing period (default: 35)
            ema_long: Second smoothing period (default: 20)
            signal_period: Signal line period (default: 10)
            **kwargs: Additional parameters

        Returns:
            numpy array: PMO values
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        n = len(close)

        # Edge case: insufficient data
        min_required = ema_short + ema_long + signal_period + 1
        if n < min_required:
            return np.full_like(close, np.nan, dtype=np.float64)

        # Calculate smoothing multipliers
        smoothing_mult1 = 2.0 / ema_short
        smoothing_mult2 = 2.0 / ema_long

        # Initialize arrays
        raw_one = np.zeros(n, dtype=np.float64)
        smoothed_one = np.zeros(n, dtype=np.float64)
        raw_two = np.zeros(n, dtype=np.float64)
        result = np.full_like(close, np.nan, dtype=np.float64)

        import pandas as pd

        # Calculate raw rate of change (ROC)
        # ROC[i] = (Close[i] / Close[i-1] - 1) * 100
        # Note: MQL uses Close[pos] / Close[pos+1], which is the same as Close[i] / Close[i-1] in Python
        mask = close[:-1] != 0
        raw_one[1:][mask] = ((close[1:][mask] / close[:-1][mask]) * 100.0) - 100.0

        # First smoothing pass
        # Vectorized EMA-like recursive smoothing
        smoothed_one = pd.Series(raw_one).ewm(alpha=smoothing_mult1, adjust=False).mean().values

        # Scale and second smoothing pass
        raw_two = 10.0 * smoothed_one

        # Second smoothing
        smoothed_two = pd.Series(raw_two).ewm(alpha=smoothing_mult2, adjust=False).mean().values

        # Signal line (simple moving average)
        # We'll use the smoothed values as the result
        # Valid values start after both smoothing periods
        start_idx = max(ema_short, ema_long) + 1

        result[start_idx:] = smoothed_two[start_idx:]

        # Calculate signal if we have enough data
        # If needed in the future, signal calculation can be fully vectorized:
        # if signal_period > 0:
        #     signal = pd.Series(result).rolling(window=signal_period).mean().values

        # We return the main PMO line (signal can be calculated separately if needed)
        # For now, just return the PMO values

        return result
