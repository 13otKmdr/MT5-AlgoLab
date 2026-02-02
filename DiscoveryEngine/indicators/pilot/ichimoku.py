from ..base import BaseIndicator
import numpy as np

class Ichimoku(BaseIndicator):
    @property
    def name(self):
        return "Ichimoku"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume,
                  tenkan_period=9, kijun_period=26, senkou_period=52, **kwargs):
        """
        Ichimoku Kinko Hyo

        Comprehensive trend indicator that consists of five lines:
        - Tenkan-sen (Conversion Line): (Highest High + Lowest Low) / 2 over N periods
        - Kijun-sen (Base Line): (Highest High + Lowest Low) / 2 over M periods
        - Senkou Span A (Leading Span A): (Tenkan-sen + Kijun-sen) / 2, shifted forward
        - Senkou Span B (Leading Span B): (Highest High + Lowest Low) / 2 over K periods, shifted forward
        - Chikou Span (Lagging Span): Current close, shifted backward

        This implementation returns the Tenkan-sen (Conversion Line).

        Parameters
        ----------
        high : np.ndarray
            High prices
        low : np.ndarray
            Low prices
        close : np.ndarray
            Close prices
        tenkan_period : int, default=9
            Tenkan-sen period
        kijun_period : int, default=26
            Kijun-sen period
        senkou_period : int, default=52
            Senkou Span B period

        Returns
        -------
        np.ndarray
            Tenkan-sen (Conversion Line) values
        """
        tenkan = np.zeros_like(close)

        for i in range(tenkan_period - 1, len(close)):
            high_slice = high[i - tenkan_period + 1:i + 1]
            low_slice = low[i - tenkan_period + 1:i + 1]
            tenkan[i] = (np.max(high_slice) + np.min(low_slice)) / 2

        return tenkan
