from ..base import BaseIndicator
import numpy as np


class Laguerre(BaseIndicator):
    """
    Laguerre Indicator

    The Laguerre indicator is a sophisticated filter that provides smooth
    trend-following signals with minimal lag. It uses a 4-stage filter
    based on Laguerre polynomials.

    Algorithm:
    - L0 = (1 - gamma) * price + gamma * L0_prev
    - L1 = -gamma * L0 + L0_prev + gamma * L1_prev
    - L2 = -gamma * L1 + L1_prev + gamma * L2_prev
    - L3 = -gamma * L2 + L2_prev + gamma * L3_prev
    - Calculate CU (cumulative upward movement) and CD (cumulative downward movement)
    - LRSI = CU / (CU + CD)

    Parameters:
    - gamma: Smoothing factor (default: 0.7)
      Lower values = more smoothing, higher values = faster response

    Reference: Based on Emerald King's Laguerre implementation
    """

    @property
    def name(self):
        return "LAGUERRE"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, gamma=0.7, **kwargs):
        """
        Calculate Laguerre indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            gamma: Smoothing factor (default: 0.7, range: 0-1)
            **kwargs: Additional parameters

        Returns:
            numpy array: Laguerre values (0 to 1)
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        n = len(close)

        # Edge case: insufficient data
        if n < 4:
            return np.full_like(close, np.nan, dtype=np.float64)

        # Initialize filter arrays
        L0 = np.zeros(n, dtype=np.float64)
        L1 = np.zeros(n, dtype=np.float64)
        L2 = np.zeros(n, dtype=np.float64)
        L3 = np.zeros(n, dtype=np.float64)
        result = np.full_like(close, np.nan, dtype=np.float64)

        # Initialize with first price
        if n > 0:
            L0[0] = close[0]
            L1[0] = close[0]
            L2[0] = close[0]
            L3[0] = close[0]

        # Calculate Laguerre filter for each bar
        for i in range(1, n):
            # Get previous values
            L0A = L0[i - 1]
            L1A = L1[i - 1]
            L2A = L2[i - 1]
            L3A = L3[i - 1]

            # Calculate current filter values
            L0[i] = (1 - gamma) * close[i] + gamma * L0A
            L1[i] = -gamma * L0[i] + L0A + gamma * L1A
            L2[i] = -gamma * L1[i] + L1A + gamma * L2A
            L3[i] = -gamma * L2[i] + L2A + gamma * L3A

            # Calculate cumulative upward/downward movement
            CU = 0.0  # Cumulative upward
            CD = 0.0  # Cumulative downward

            if L0[i] >= L1[i]:
                CU += L0[i] - L1[i]
            else:
                CD += L1[i] - L0[i]

            if L1[i] >= L2[i]:
                CU += L1[i] - L2[i]
            else:
                CD += L2[i] - L1[i]

            if L2[i] >= L3[i]:
                CU += L2[i] - L3[i]
            else:
                CD += L3[i] - L2[i]

            # Calculate Laguerre RSI
            if CU + CD != 0:
                result[i] = CU / (CU + CD)
            else:
                result[i] = 0.5  # Neutral

        # First value is NaN (insufficient filter history)
        result[0] = np.nan

        return result
