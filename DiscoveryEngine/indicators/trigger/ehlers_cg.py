from ..base import BaseIndicator
import numpy as np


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

        # Vectorized calculation using 1D convolution
        # Numerator weights: [1, 2, ..., length]
        num_weights = np.arange(1, length + 1, dtype=np.float64)

        # Denominator weights: [1, 1, ..., 1]
        den_weights = np.ones(length, dtype=np.float64)

        # Apply convolution
        # np.convolve(price, num_weights, mode='valid') correctly matches the loop logic:
        # For a window of size L ending at index i, it computes:
        # sum(price[i - c] * num_weights[c]) for c in 0..L-1
        # Because convolution inherently reverses the second array (the weights),
        # we don't need to reverse num_weights here, the default behavior aligns perfectly
        # with the original O(N*L) lookback loop.
        numerator = np.convolve(price, num_weights, mode='valid')
        denominator = np.convolve(price, den_weights, mode='valid')

        # Calculate CG values, handling division by zero
        with np.errstate(divide='ignore', invalid='ignore'):
            cg_valid = -numerator / denominator + (length + 1.0) / 2.0

            # Replicate original logic: if denominator is 0, cg is 0.0
            cg_valid = np.where(denominator != 0, cg_valid, 0.0)

        # Assign valid results back to the result array
        result[length - 1:] = cg_valid

        return result
