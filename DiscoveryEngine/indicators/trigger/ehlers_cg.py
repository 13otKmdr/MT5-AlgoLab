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

        # Calculate CG for each bar using vectorized convolution
        # We need sum_{count=0}^{length-1} (1 + count) * price[i - count]
        # np.convolve(price, w, mode='valid') computes sum_{j} w[j] * price[i - j]
        # So weights should be [1, 2, ..., length]
        w_num = np.arange(1, length + 1)
        w_den = np.ones(length)

        num_vec = np.convolve(price, w_num, mode='valid')
        den_vec = np.convolve(price, w_den, mode='valid')

        # Avoid division by zero
        mask = den_vec != 0

        # Calculate valid CG values
        valid_res = np.zeros_like(num_vec, dtype=np.float64)
        valid_res[mask] = -num_vec[mask] / den_vec[mask] + (length + 1.0) / 2.0

        # Assign back to result array
        result[length - 1:] = valid_res

        return result
