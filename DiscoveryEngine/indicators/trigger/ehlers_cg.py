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

        # Calculate CG using vectorized 1D convolution.
        # Original loop computes:
        # numerator = sum_{c=0}^{L-1} (1+c) * price[i-c]
        # denominator = sum_{c=0}^{L-1} price[i-c]
        # Convolving with reversed weights inherently matches the i-c backward iteration.

        weights_num = np.arange(1, length + 1).astype(np.float64)
        weights_den = np.ones(length, dtype=np.float64)

        numerator = np.convolve(price, weights_num, mode='valid')
        denominator = np.convolve(price, weights_den, mode='valid')

        with np.errstate(divide='ignore', invalid='ignore'):
            cg_valid = -numerator / denominator + (length + 1.0) / 2.0
            # Where denominator is 0, original code sets result to 0.0
            cg_valid = np.where(denominator != 0, cg_valid, 0.0)

        # The 'valid' convolution results map to index length-1 up to n-1
        result[length - 1:] = cg_valid

        return result
