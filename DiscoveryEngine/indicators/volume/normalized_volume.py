from ..base import BaseIndicator
import numpy as np
import pandas as pd

class NormalizedVolume(BaseIndicator):
    """
    Normalized Volume indicator.

    Normalizes volume as a percentage of its moving average.
    Values above 100 indicate above-average volume, below 100 indicates below-average.
    """
    @property
    def name(self):
        return "NORMALIZED_VOLUME"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        """
        Calculate Normalized Volume.

        Formula: Volume / SMA(Volume, period) * 100

        Args:
            period: Period for volume moving average (default: 14)

        Returns:
            numpy array of normalized volume values
        """
        if len(volume) < period:
            return np.full(len(volume), np.nan)

        # Calculate simple moving average of volume
        vol_ma = pd.Series(volume).rolling(window=period, min_periods=1).mean().values

        # Calculate normalized volume
        normalized = np.where(
            vol_ma > 0,
            volume / vol_ma * 100,
            np.nan
        )

        # Set values to NaN until we have enough data
        result = np.full(len(volume), np.nan)
        result[period-1:] = normalized[period-1:]

        return result
