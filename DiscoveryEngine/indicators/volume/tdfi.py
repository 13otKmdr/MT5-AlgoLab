from ..base import BaseIndicator
import numpy as np
import pandas as pd

class TDFI(BaseIndicator):
    """
    Trend Direction Force Index (TDFI).

    A smoothed force index variant that combines price change and volume
    to measure the strength of price movements.
    """
    @property
    def name(self):
        return "TDFI"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume,
                  period=13, smooth_period=3, price_type='close', **kwargs):
        """
        Calculate Trend Direction Force Index.

        Formula: EMA(Price_Change * Volume, smooth_period)

        Args:
            period: Period for price change calculation (default: 13)
            smooth_period: Smoothing period for final EMA (default: 3)
            price_type: Price to use ('close', 'typical', default: 'close')

        Returns:
            numpy array of TDFI values
        """
        # Select price based on price_type
        if price_type == 'close':
            price = close
        elif price_type == 'typical':
            price = (high + low + close) / 3
        else:
            price = close

        if len(price) < period + smooth_period:
            return np.full(len(price), np.nan)

        # Calculate price change
        price_change = np.diff(price, prepend=price[0])

        # Calculate raw force index (price change * volume)
        force_index = price_change * volume

        # Smooth the force index
        tdfi = pd.Series(force_index).ewm(span=smooth_period, adjust=False).mean().values

        # Set values to NaN until we have enough data
        result = np.full(len(price), np.nan)
        result[period + smooth_period - 1:] = tdfi[period + smooth_period - 1:]

        return result
