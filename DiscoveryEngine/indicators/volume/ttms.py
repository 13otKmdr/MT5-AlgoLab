from ..base import BaseIndicator
import numpy as np
import pandas as pd

class TTMS(BaseIndicator):
    """
    TTMS (TTM Squeeze) indicator.

    Combines Bollinger Bands and Keltner Channels to identify squeeze conditions.
    Positive values indicate expansion, negative values indicate squeeze.
    """
    @property
    def name(self):
        return "TTMS"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume,
                  bb_length=20, bb_dev=2.0,
                  keltner_length=20, keltner_smooth_length=20,
                  keltner_smooth_method=0, keltner_dev=2.0,
                  **kwargs):
        """
        Calculate TTMS (TTM Squeeze).

        Uses Bollinger Bands and Keltner Channels to calculate squeeze.
        TTMS = (Keltner High - Keltner Low) / (Bollinger Upper - Bollinger Lower) - 1

        Args:
            bb_length: Bollinger Bands period (default: 20)
            bb_dev: Bollinger Bands deviation (default: 2.0)
            keltner_length: Keltner Channel period (default: 20)
            keltner_smooth_length: Keltner smoothing period (default: 20)
            keltner_smooth_method: Keltner smoothing method (0=SMA, 1=EMA, default: 0)
            keltner_dev: Keltner deviation multiplier (default: 2.0)

        Returns:
            numpy array of TTMS values
        """
        if len(close) < max(bb_length, keltner_length, keltner_smooth_length):
            return np.full(len(close), np.nan)

        # Calculate ATR for Keltner channels
        tr = np.maximum(
            high - low,
            np.maximum(
                np.abs(high - np.roll(close, 1)),
                np.abs(low - np.roll(close, 1))
            )
        )
        atr = pd.Series(tr).rolling(window=keltner_smooth_length, min_periods=1).mean().values

        # Calculate Keltner channels
        if keltner_smooth_method == 0:  # SMA
            keltner_ma = pd.Series(close).rolling(window=keltner_length, min_periods=1).mean().values
        else:  # EMA
            keltner_ma = pd.Series(close).ewm(span=keltner_length, adjust=False).mean().values

        keltner_high = keltner_ma + keltner_dev * atr
        keltner_low = keltner_ma - keltner_dev * atr

        # Calculate Bollinger Bands
        bb_ma = pd.Series(close).rolling(window=bb_length, min_periods=1).mean().values
        bb_std = pd.Series(close).rolling(window=bb_length, min_periods=1).std().values
        bb_upper = bb_ma + bb_dev * bb_std
        bb_lower = bb_ma - bb_dev * bb_std

        # Calculate TTMS
        ttms = np.where(
            (bb_upper - bb_lower) > 0,
            (keltner_high - keltner_low) / (bb_upper - bb_lower) - 1,
            0
        )

        # Set values to NaN until we have enough data
        min_period = max(bb_length, keltner_length, keltner_smooth_length)
        result = np.full(len(close), np.nan)
        result[min_period-1:] = ttms[min_period-1:]

        return result
