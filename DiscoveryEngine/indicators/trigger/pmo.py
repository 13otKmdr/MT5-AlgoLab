from ..base import BaseIndicator
import numpy as np
import pandas as pd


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

        # Calculate raw rate of change (ROC)
        raw_one = np.zeros(n, dtype=np.float64)
        with np.errstate(divide='ignore', invalid='ignore'):
            raw_one[1:] = ((close[1:] / close[:-1]) * 100.0) - 100.0

        # Handle division by zero
        raw_one[np.isinf(raw_one)] = 0.0
        raw_one[np.isnan(raw_one)] = 0.0

        # First smoothing pass
        smoothing_mult1 = 2.0 / ema_short
        smoothed_one = pd.Series(raw_one).ewm(alpha=smoothing_mult1, adjust=False).mean().values

        # Scale and second smoothing pass
        raw_two = 10.0 * smoothed_one
        smoothing_mult2 = 2.0 / ema_long
        smoothed_two = pd.Series(raw_two).ewm(alpha=smoothing_mult2, adjust=False).mean().values

        # Formatting result as original
        result = np.full_like(close, np.nan, dtype=np.float64)
        start_idx = max(ema_short, ema_long) + 1

        if start_idx < n:
            result[start_idx:] = smoothed_two[start_idx:]

        return result
