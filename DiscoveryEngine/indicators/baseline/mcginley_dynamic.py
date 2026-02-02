from ..base import BaseIndicator
import numpy as np
import pandas as pd

class McGinleyDynamic(BaseIndicator):
    @property
    def name(self):
        return "MCGINLEY_DYNAMIC"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=12, constant=5.0, ma_method='ema', **kwargs):
        """
        McGinley Dynamic - Adaptive moving average that adjusts speed based on market volatility.

        Formula: MD[i] = MA[i-1] + (Price - MA[i-1]) / (k * period * (Price / MA[i-1])^4)

        Parameters:
        - period: Lookback period for the base moving average (default: 12)
        - constant: The McGinley constant k, controls adaptation speed (default: 5.0)
        - ma_method: Base MA method - 'sma', 'ema', 'smma', 'lwma', or 'generic' (default: 'ema')
        """
        # Handle edge case: empty input
        if len(close) == 0:
            return np.array([])

        # Calculate base moving average
        if ma_method == 'ema':
            ma = pd.Series(close).ewm(span=period, adjust=False).mean().values
        elif ma_method == 'sma':
            ma = pd.Series(close).rolling(window=period).mean().values
        elif ma_method == 'smma':
            # Smoothed Moving Average
            ma = np.zeros_like(close)
            if len(close) >= period:
                ma[period-1] = np.mean(close[:period])
                for i in range(period, len(close)):
                    ma[i] = (ma[i-1] * (period - 1) + close[i]) / period
        elif ma_method == 'lwma':
            # Linearly Weighted Moving Average
            ma = np.zeros_like(close)
            weights = np.arange(1, period + 1)
            for i in range(period - 1, len(close)):
                ma[i] = np.dot(close[i - period + 1:i + 1], weights) / weights.sum()
        elif ma_method == 'generic':
            # Generic MA = average of SMA, EMA, SMMA, LWMA
            sma = pd.Series(close).rolling(window=period).mean().values
            ema = pd.Series(close).ewm(span=period, adjust=False).mean().values

            smma = np.zeros_like(close)
            if len(close) >= period:
                smma[period-1] = np.mean(close[:period])
                for i in range(period, len(close)):
                    smma[i] = (smma[i-1] * (period - 1) + close[i]) / period

            lwma = np.zeros_like(close)
            weights = np.arange(1, period + 1)
            for i in range(period - 1, len(close)):
                lwma[i] = np.dot(close[i - period + 1:i + 1], weights) / weights.sum()

            ma = (sma + ema + smma + lwma) / 4.0
        else:
            # Default to EMA
            ma = pd.Series(close).ewm(span=period, adjust=False).mean().values

        # Calculate McGinley Dynamic
        result = np.zeros_like(close)

        # First value cannot be calculated (need previous MA value)
        result[0] = np.nan

        for i in range(1, len(close)):
            ma_prev = ma[i - 1]
            price = close[i]

            # Handle edge cases
            if ma_prev == 0 or np.isnan(ma_prev):
                result[i] = np.nan
                continue

            # Calculate ratio
            ratio = price / ma_prev

            # Calculate adjustment factor
            # Add epsilon to prevent division by zero
            denominator = constant * period * (ratio ** 4) + 1e-10

            # McGinley Dynamic formula
            result[i] = ma_prev + (price - ma_prev) / denominator

        return result
