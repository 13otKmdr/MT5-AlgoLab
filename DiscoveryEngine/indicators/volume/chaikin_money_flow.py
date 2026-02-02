from ..base import BaseIndicator
import numpy as np
import pandas as pd

class ChaikinMoneyFlow(BaseIndicator):
    """
    Twiggs Money Flow Indicator

    Improved version of Chaikin Money Flow (CMF) with better gap handling.
    Uses True Range instead of High-Low for price action calculation.
    Uses Welles Wilder smoothing (exponential) instead of simple summation.

    From StoneHillFOREX Confirmation category, mapped to volume type.

    Parameters:
    -----------
    period : int
        Smoothing period (default: 21)
    """
    @property
    def name(self):
        return "CHAIKIN_MONEY_FLOW"

    @property
    def type(self):
        return "volume"

    def calculate(self, open_p, high, low, close, volume, period=21, **kwargs):
        """
        Calculate Twiggs Money Flow indicator.

        Formula:
        1. True Range High = max(High, previous Close)
        2. True Range Low = min(Low, previous Close)
        3. True Range = TRH - TRL
        4. AD = Volume * (2*Close - TRL - TRH) / TR (if TR != 0)
        5. Smooth AD using Welles Wilder smoothing
        6. Smooth Volume using Welles Wilder smoothing
        7. TMF = Smoothed_AD / Smoothed_Volume

        Parameters:
        -----------
        open_p : np.ndarray
            Open prices (not used in calculation)
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        volume : np.ndarray
            Volume data
        period : int
            Smoothing period (default: 21)

        Returns:
        --------
        np.ndarray
            Twiggs Money Flow values
        """
        if len(close) < 2:
            return np.full_like(close, np.nan, dtype=np.float64)

        # Calculate True Range High and Low
        # TRH = max(High[i], Close[i-1])
        # TRL = min(Low[i], Close[i-1])
        trh = np.maximum(high, np.roll(close, 1))
        trl = np.minimum(low, np.roll(close, 1))

        # True Range
        tr = trh - trl

        # Calculate Accumulation/Distribution
        # AD = Volume * (2*Close - TRL - TRH) / TR
        # Avoid division by zero
        ad = np.zeros_like(close, dtype=np.float64)
        valid_tr = tr > 0
        ad[valid_tr] = volume[valid_tr] * (2 * close[valid_tr] - trl[valid_tr] - trh[valid_tr]) / tr[valid_tr]

        # First value: set to AD (will be smoothed)
        # Welles Wilder smoothing: RMA[i] = alpha * value[i] + (1-alpha) * RMA[i-1]
        # where alpha = 1/period
        alpha = 1.0 / period

        # Smooth AD using Welles Wilder smoothing
        smoothed_ad = np.zeros_like(ad, dtype=np.float64)
        smoothed_ad[0] = ad[0]
        for i in range(1, len(ad)):
            smoothed_ad[i] = alpha * ad[i] + (1 - alpha) * smoothed_ad[i-1]

        # Smooth Volume using Welles Wilder smoothing
        smoothed_vol = np.zeros_like(volume, dtype=np.float64)
        smoothed_vol[0] = volume[0]
        for i in range(1, len(volume)):
            smoothed_vol[i] = alpha * volume[i] + (1 - alpha) * smoothed_vol[i-1]

        # Calculate Twiggs Money Flow
        tmf = np.zeros_like(close, dtype=np.float64)
        valid_vol = smoothed_vol > 0
        tmf[valid_vol] = smoothed_ad[valid_vol] / smoothed_vol[valid_vol]

        # Set early values to NaN (insufficient data for proper smoothing)
        tmf[:period] = np.nan

        return tmf
