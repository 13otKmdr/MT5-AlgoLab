from ..base import BaseIndicator
import numpy as np
import pandas as pd

class HullMA(BaseIndicator):
    @property
    def name(self):
        return "HullMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=14, **kwargs):
        # Helper function for WMA
        def wma(prices, p):
            weights = np.arange(1, p + 1)
            w_sum = weights.sum()

            ret = np.full(len(prices), np.nan)
            if len(prices) < p:
                return ret

            # Convolve with reversed weights
            conv = np.convolve(prices, weights[::-1], mode='valid') / w_sum
            ret[p-1:] = conv
            return ret

        half_period = int(period / 2)
        sqrt_period = int(np.sqrt(period))
        
        wma_half = wma(close, half_period)
        wma_full = wma(close, period)
        
        raw_hma = 2 * wma_half - wma_full
        hma = wma(raw_hma, sqrt_period)

        return hma
