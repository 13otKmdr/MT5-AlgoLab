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
        # Ensure float64
        price = (high + low) / 2.0

        # Vectorized implementation using convolution
        # Numerator corresponds to weighted sum with weights [1, 2, ..., Length]
        # applied to [price[i], price[i-1], ..., price[i-(L-1)]]
        weights = np.arange(1, length + 1, dtype=np.float64)
        numerator_valid = np.convolve(price, weights, mode='valid')

        # Denominator is simple sum over window
        weights_ones = np.ones(length, dtype=np.float64)
        denominator_valid = np.convolve(price, weights_ones, mode='valid')

        # Calculate CG for valid range
        cg_valid = np.zeros_like(denominator_valid)
        mask = denominator_valid != 0

        # Formula: CG = -Numerator / Denominator + (Length + 1) / 2
        cg_valid[mask] = -numerator_valid[mask] / denominator_valid[mask] + (length + 1.0) / 2.0

        # Construct full result array
        result = np.full_like(close, np.nan, dtype=np.float64)
        # Valid values start at index 'length - 1'
        result[length-1:] = cg_valid

        return result
