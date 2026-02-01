from ..base import BaseIndicator
import numpy as np
import pandas as pd

class Silence(BaseIndicator):
    """
    Silence indicator.

    Measures market silence by analyzing price movement and volatility.
    Returns two lines: aggressiveness (price momentum) and volatility.
    """
    @property
    def name(self):
        return "SILENCE"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume,
                  my_period=12, buff_size=96, **kwargs):
        """
        Calculate Silence indicator.

        Args:
            my_period: Lookback period for calculation (default: 12)
            buff_size: Buffer size for normalization (default: 96)

        Returns:
            numpy array containing aggressiveness values (0-100 normalized)
        """
        if len(close) < my_period + buff_size:
            return np.full(len(close), np.nan)

        n = len(close)
        result = np.full(n, np.nan)

        # Calculate aggressiveness for each bar
        for i in range(buff_size, n - my_period + 1):
            # Calculate price movement (B value)
            B = 0
            for x in range(i + my_period - 1, i - 1, -1):
                if close[x] > open_p[x]:  # Bullish candle
                    B += (close[x] - close[x + 1])
                else:  # Bearish candle
                    B += (close[x + 1] - close[x])

            # Normalize by period and points (simplified)
            aggressiveness = B / my_period

            # Get high and low for the period
            period_high = np.max(high[i:i + my_period])
            period_low = np.min(low[i:i + my_period])

            # Calculate volatility
            volatility = (period_high - period_low) / my_period

            # Normalize aggressiveness to 0-100 scale
            result[i] = np.clip(aggressiveness, 0, 100)

        return result
