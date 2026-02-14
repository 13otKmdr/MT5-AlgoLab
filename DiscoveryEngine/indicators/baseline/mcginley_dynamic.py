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
            # Smoothed Moving Average (Vectorized)
            ma = np.zeros_like(close)
            if len(close) >= period:
                # Initialize with mean of first 'period' elements
                initial_val = np.mean(close[:period])
                # Construct input series for recursive calculation
                input_series = np.concatenate(([initial_val], close[period:]))
                # Calculate EWM
                ewm_vals = pd.Series(input_series).ewm(alpha=1.0/period, adjust=False).mean().values
                ma[period-1:] = ewm_vals

        elif ma_method == 'lwma':
            # Linearly Weighted Moving Average (Vectorized)
            weights = np.arange(1, period + 1)
            w_sum = weights.sum()
            ma = np.zeros_like(close)
            if len(close) >= period:
                # Convolve reverses the kernel, so we need to reverse weights to match np.dot
                ma[period-1:] = np.convolve(close, weights[::-1], mode='valid') / w_sum

        elif ma_method == 'generic':
            # Generic MA = average of SMA, EMA, SMMA, LWMA
            sma = pd.Series(close).rolling(window=period).mean().values
            ema = pd.Series(close).ewm(span=period, adjust=False).mean().values

            smma = np.zeros_like(close)
            if len(close) >= period:
                # Vectorized SMMA logic
                initial_val = np.mean(close[:period])
                input_series = np.concatenate(([initial_val], close[period:]))
                ewm_vals = pd.Series(input_series).ewm(alpha=1.0/period, adjust=False).mean().values
                smma[period-1:] = ewm_vals

            # Vectorized LWMA
            lwma = np.zeros_like(close)
            weights = np.arange(1, period + 1)
            w_sum = weights.sum()
            if len(close) >= period:
                # Convolve reverses the kernel, so we need to reverse weights to match np.dot
                lwma[period-1:] = np.convolve(close, weights[::-1], mode='valid') / w_sum

            ma = (sma + ema + smma + lwma) / 4.0
        else:
            # Default to EMA
            ma = pd.Series(close).ewm(span=period, adjust=False).mean().values

        # Calculate McGinley Dynamic
        # Vectorized implementation

        # Shift ma array to align previous values
        ma_prev = np.roll(ma, 1)
        ma_prev[0] = np.nan

        # Identify valid indices to process
        # ma_prev must be valid (not NaN) and non-zero to avoid division errors
        valid_mask = (ma_prev != 0) & (~np.isnan(ma_prev))

        # Initialize result array with NaNs
        result = np.full_like(close, np.nan, dtype=np.float64)

        if np.any(valid_mask):
            mp = ma_prev[valid_mask]
            p = close[valid_mask]

            # Vectorized calculation
            ratio = p / mp
            denominator = constant * period * (ratio ** 4) + 1e-10
            result[valid_mask] = mp + (p - mp) / denominator

        return result
