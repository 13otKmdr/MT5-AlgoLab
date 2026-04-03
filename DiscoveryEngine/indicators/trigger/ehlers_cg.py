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

        # Initialize result array
        result = np.full_like(close, np.nan, dtype=np.float64)

        # Edge case: insufficient data
        if n < length:
            return result

        # Calculate median price (High + Low) / 2
        price = (high + low) / 2.0

        # Vectorized calculation using 1D convolution
        # For a given i, we want sum_{count=0}^{length-1} (1 + count) * price[i - count]
        # This is exactly the definition of discrete convolution: (price * weights)[i]
        # where weights[count] = 1 + count
        # Note: np.convolve inherently reverses the weights array before sliding
        weights = np.arange(1.0, length + 1.0, dtype=np.float64)

        # Mode 'valid' returns only where the signals overlap completely,
        # which corresponds exactly to i from (length - 1) to n.
        numerator = np.convolve(price, weights, mode='valid')
        denominator = np.convolve(price, np.ones(length, dtype=np.float64), mode='valid')

        with np.errstate(divide='ignore', invalid='ignore'):
            cg = -numerator / denominator + (length + 1.0) / 2.0

        # Handle zero denominator
        cg = np.where(denominator != 0, cg, 0.0)

        # The valid convolution result starts at index length - 1
        result[length - 1:] = cg

        return result
