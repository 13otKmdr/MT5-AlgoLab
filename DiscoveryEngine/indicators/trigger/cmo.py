from ..base import BaseIndicator
import numpy as np
import pandas as pd


class CMO(BaseIndicator):
    """
    Chande Momentum Oscillator

    The Chande Momentum Oscillator (CMO) is a momentum indicator that measures
    the strength of a trend. It oscillates between +100 and -100, with extreme
    values indicating overbought or oversold conditions.

    Formula:
    - diff[i] = price[i] - price[i-1]
    - If diff > 0: cmo1[i] = diff (up momentum)
    - If diff < 0: cmo2[i] = -diff (down momentum)
    - s1 = SMA(cmo1, period)
    - s2 = SMA(cmo2, period)
    - CMO = 100 * (s1 - s2) / (s1 + s2)

    Parameters:
    - period: Calculation period (default: 9)
    - price_type: Price type to use (default: 'close')

    Reference: Tushar Chande's momentum indicator
    """

    @property
    def name(self):
        return "CMO"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=9, price_type='close', **kwargs):
        """
        Calculate Chande Momentum Oscillator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            period: Calculation period (default: 9)
            price_type: Price type to use ('close', 'open', 'high', 'low', 'typical', 'median')
            **kwargs: Additional parameters

        Returns:
            numpy array: CMO values (-100 to +100)
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        # Select price based on price_type
        if price_type == 'close':
            price = close
        elif price_type == 'open':
            price = open_p
        elif price_type == 'high':
            price = high
        elif price_type == 'low':
            price = low
        elif price_type == 'typical':
            price = (high + low + close) / 3
        elif price_type == 'median':
            price = (high + low) / 2
        else:
            price = close

        # Edge case: insufficient data
        if len(price) < period + 1:
            return np.full_like(price, np.nan, dtype=np.float64)

        # Calculate price differences (diff[i] = price[i] - price[i-1])
        diff = np.diff(price, prepend=price[0])

        # Initialize up and down momentum arrays
        cmo1 = np.zeros_like(diff)  # Up momentum
        cmo2 = np.zeros_like(diff)  # Down momentum

        # Separate positive and negative changes
        cmo1[diff > 0] = diff[diff > 0]
        cmo2[diff < 0] = -diff[diff < 0]

        # Calculate moving averages using pandas rolling
        s1 = pd.Series(cmo1).rolling(window=period, min_periods=period).mean().values
        s2 = pd.Series(cmo2).rolling(window=period, min_periods=period).mean().values

        # Calculate CMO
        cmo = np.zeros_like(price, dtype=np.float64)

        # Valid values start after period
        for i in range(period, len(price)):
            summ = s1[i] + s2[i]
            if summ != 0:
                cmo[i] = ((s1[i] - s2[i]) / summ) * 100
            else:
                cmo[i] = 0.0

        # First 'period' values are NaN
        cmo[:period] = np.nan

        return cmo
