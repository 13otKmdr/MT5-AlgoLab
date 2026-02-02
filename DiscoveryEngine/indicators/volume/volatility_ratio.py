from ..base import BaseIndicator
import numpy as np
import pandas as pd

class VolatilityRatio(BaseIndicator):
    """
    Volatility Ratio indicator.

    Compares current volatility to historical volatility.
    Values > 1 indicate current volatility is higher than average.
    """
    @property
    def name(self):
        return "VOLATILITY_RATIO"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=25, price_type='close', **kwargs):
        """
        Calculate Volatility Ratio.

        Formula: Current Std Dev / Average Std Dev over period

        Args:
            period: Volatility period (default: 25)
            price_type: Price to use ('close', 'open', 'high', 'low', 'typical', default: 'close')

        Returns:
            numpy array of volatility ratio values
        """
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
        else:
            price = close

        if len(price) < period + 1:
            return np.full(len(price), np.nan)

        # Calculate rolling standard deviation
        rolling_std = pd.Series(price).rolling(window=period, min_periods=1).std().values

        # Calculate average of rolling std dev
        avg_std = pd.Series(rolling_std).rolling(window=period, min_periods=1).mean().values

        # Calculate volatility ratio
        vol_ratio = np.where(
            avg_std > 0,
            rolling_std / avg_std,
            1
        )

        # Set values to NaN until we have enough data
        result = np.full(len(price), np.nan)
        result[period:] = vol_ratio[period:]

        return result
