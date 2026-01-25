from ..base import BaseIndicator
import numpy as np
import pandas as pd

class HistoricalVolatility(BaseIndicator):
    @property
    def name(self):
        return "HistoricalVolatility"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, period=20, **kwargs):
        log_returns = np.log(close / np.roll(close, 1))
        # Handle nan/inf from division by zero or log of non-positive numbers
        log_returns = np.nan_to_num(log_returns, nan=0.0, posinf=0.0, neginf=0.0)
        return pd.Series(log_returns).rolling(period).std().values * np.sqrt(252) * 100
