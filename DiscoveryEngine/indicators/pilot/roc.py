from ..base import BaseIndicator
import numpy as np

class ROC(BaseIndicator):
    @property
    def name(self):
        return "ROC"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=10, **kwargs):
        """
        Rate of Change (ROC)

        Measures the percentage change in price over N periods.
        Formula: ((Close - Close N periods ago) / Close N periods ago) * 100

        Parameters
        ----------
        close : np.ndarray
            Close prices
        period : int, default=10
            Number of periods to look back

        Returns
        -------
        np.ndarray
            ROC values as percentage
        """
        prev_prices = np.roll(close, period)
        roc = np.zeros_like(close, dtype=np.float64)

        # Safe division mask
        mask = (prev_prices != 0) & (~np.isnan(prev_prices))
        mask[:period] = False

        roc[mask] = ((close[mask] - prev_prices[mask]) / prev_prices[mask]) * 100
        return roc
