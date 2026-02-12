from ..base import BaseIndicator
import numpy as np

class HMA(BaseIndicator):
    """Hull Moving Average (HMA).

    The Hull Moving Average is a fast moving average with minimal lag.
    It uses weighted moving averages of different periods to achieve
    smoothness and responsiveness.

    Parameters
    ----------
    InpPeriod : int, default=21
        The period for the HMA calculation.
    InpPrice : str, default='PRICE_CLOSE'
        Price type to use (not currently used, always close).

    Returns
    -------
    np.ndarray
        HMA values with same shape as input.
    """

    @property
    def name(self):
        return 'HMA'

    @property
    def type(self):
        return 'baseline'

    def calculate(self, open_p, high, low, close, volume, **kwargs):
        InpPeriod = kwargs.get('InpPeriod', 21)
        InpPrice = kwargs.get('InpPrice', 'PRICE_CLOSE')

        n = len(close)
        result = np.full(n, np.nan)

        if n < InpPeriod:
            return result

        # HMA formula: WMA(2 * WMA(n/2) - WMA(n), sqrt(n))
        half_period = int(InpPeriod / 2)
        sqrt_period = int(np.sqrt(InpPeriod))

        # Helper function for WMA
        def wma(prices, period):
            if len(prices) < period:
                return np.full(len(prices), np.nan)

            weights = np.arange(1, period + 1)
            weights_sum = weights.sum()

            # Vectorized WMA calculation using convolution
            # convolve(prices, weights[::-1], mode='valid') computes the weighted sum
            # such that result[i] corresponds to the window ending at index i + period - 1
            # We reverse weights because np.convolve performs convolution (flips kernel),
            # but we want correlation (dot product without flip).
            raw = np.convolve(prices, weights[::-1], mode='valid') / weights_sum

            # Create result array initialized with NaNs
            wma_result = np.full(len(prices), np.nan)

            # Place the valid convolution results starting from index `period - 1`
            # This matches the loop implementation where result[i] is computed for i >= period - 1
            wma_result[period - 1:] = raw

            return wma_result

        # Calculate WMAs
        wma_n = wma(close, InpPeriod)
        wma_half = wma(close, half_period)

        # Calculate 2 * WMA(n/2) - WMA(n)
        raw_hma = 2 * wma_half - wma_n

        # Final WMA with sqrt(n) period
        result = wma(raw_hma, sqrt_period)

        return result
