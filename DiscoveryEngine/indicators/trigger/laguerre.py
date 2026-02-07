"""
Laguerre Indicator Implementation
"""
import numpy as np
import pandas as pd
from ..base import BaseIndicator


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
        n = len(close)
        if n == 0:
            return np.array([])

        # Edge case: insufficient data
        if n < 4:
            return np.full_like(close, np.nan, dtype=np.float64)

        # L0 calculation: simple EMA with alpha = 1 - gamma
        # L0[i] = (1 - gamma) * close[i] + gamma * L0[i-1]
        l0 = pd.Series(close).ewm(alpha=1 - gamma, adjust=False).mean().values

        # Helper function for subsequent filters L1, L2, L3
        # L_next[i] = -gamma * L_curr[i] + L_curr[i-1] + gamma * L_next[i-1]
        def apply_filter(source_l, prev_l_init):
            # Calculate input term: -gamma * source_l[i] + source_l[i-1]
            source_l_prev = np.roll(source_l, 1)
            # source_l_prev[0] is source_l[-1], which is incorrect, but we override index 0 later

            input_term = -gamma * source_l + source_l_prev

            # We want y[i] = input_term[i] + gamma * y[i-1]
            # pd.ewm(alpha=1-gamma) computes: y[i] = (1-gamma)*x[i] + gamma*y[i-1]
            # So we set x[i] = input_term[i] / (1-gamma)

            ewm_input = input_term / (1 - gamma)

            # Initialization: L_next[0] = prev_l_init (usually close[0])
            # Since ewm(adjust=False) sets y[0] = x[0], we force x[0] = prev_l_init
            ewm_input[0] = prev_l_init

            return pd.Series(ewm_input).ewm(alpha=1 - gamma, adjust=False).mean().values

        l1 = apply_filter(l0, close[0])
        l2 = apply_filter(l1, close[0])
        l3 = apply_filter(l2, close[0])

        # Calculate RSI
        # CU/CD calculation vectorized

        # We need to sum differences for pairs (L0, L1), (L1, L2), (L2, L3)
        diffs = [
            l0 - l1,
            l1 - l2,
            l2 - l3
        ]

        cu = np.zeros(n)
        cd = np.zeros(n)

        for diff in diffs:
            # Add positive diffs to CU, absolute value of negative diffs to CD
            cu += np.maximum(diff, 0)
            cd += np.maximum(-diff, 0)

        denominator = cu + cd

        # Avoid division by zero
        # Original logic: if denominator != 0, result = cu / denominator, else 0.5 (neutral)
        with np.errstate(divide='ignore', invalid='ignore'):
            rsi = np.where(denominator != 0, cu / denominator, 0.5)

        # First value is NaN (insufficient filter history)
        rsi[0] = np.nan

        return rsi
