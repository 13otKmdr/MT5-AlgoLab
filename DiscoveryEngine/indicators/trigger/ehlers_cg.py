from ..base import BaseIndicator
import numpy as np
import pandas as pd


class EhlersCG(BaseIndicator):
    """
    Ehlers Center of Gravity Oscillator

    The Center of Gravity (CG) oscillator by John Ehlers identifies the
    turning points in price data. It's based on the observation that
    price action over a window tends to distribute around a central point.

    Algorithm:
    - For each bar, calculate weighted price over Length period:
      - Numerator = sum((1 + count) * price[count]) for count in 0..Length-1
      - Denominator = sum(price[count]) for count in 0..Length-1
    - CG = -Numerator / Denominator + (Length + 1) / 2
    - Uses median price (High + Low) / 2

    Parameters:
    - length: Calculation period (default: 10)

    Reference: "Cybernetics Analysis for Stock and Futures" by John F. Ehlers
    """

    @property
    def name(self):
        return "EHLERS_CG"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, length=10, **kwargs):
        """
        Calculate Ehlers Center of Gravity oscillator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            length: Calculation period (default: 10)
            **kwargs: Additional parameters

        Returns:
            numpy array: CG oscillator values
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        n = len(close)

        # Edge case: insufficient data
        if n < length:
            return np.full_like(close, np.nan, dtype=np.float64)

        # Calculate median price (High + Low) / 2
        price = (high + low) / 2.0

        # Initialize result array
        result = np.full_like(close, np.nan, dtype=np.float64)

        # Vectorized implementation for performance (replaces O(N * length) loop)
        # Weights for the numerator: [length, length-1, ..., 2, 1]
        # np.convolve with mode='valid' reverses the weights and slides them across the array
        # effectively doing: sum((1 + count) * price[i - count])
        weights = np.arange(1, length + 1)

        # Calculate rolling sum for numerator
        numerator = np.convolve(price, weights, mode='valid')

        # Calculate rolling sum for denominator (using np.convolve for pure numpy speed)
        denominator = np.convolve(price, np.ones(length), mode='valid')

        # Calculate valid CG values safely
        cg_valid = np.zeros_like(numerator, dtype=np.float64)

        with np.errstate(divide='ignore', invalid='ignore'):
            # Calculate CG where denominator != 0
            valid_mask = denominator != 0
            cg_valid[valid_mask] = -numerator[valid_mask] / denominator[valid_mask] + (length + 1.0) / 2.0

        # Assign calculated values to the correct positions in the result array
        result[length - 1:] = cg_valid

        return result
