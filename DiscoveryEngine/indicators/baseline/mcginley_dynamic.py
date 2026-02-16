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

        # Ensure input is float
        close = close.astype(np.float64)

        # Calculate base moving average
        if ma_method == 'ema':
            ma = pd.Series(close).ewm(span=period, adjust=False).mean().values
        elif ma_method == 'sma':
            ma = pd.Series(close).rolling(window=period).mean().values
        elif ma_method == 'smma':
            # Smoothed Moving Average - Optimized
            # SMMA is equivalent to EMA with alpha = 1/period
            ma = pd.Series(close).ewm(alpha=1/period, adjust=False).mean().values
        elif ma_method == 'lwma':
            # Linearly Weighted Moving Average - Optimized
            weights = np.arange(1, period + 1).astype(np.float64)
            w_sum = weights.sum()

            if len(close) >= period:
                # Use convolve with mode='valid' and reversed weights
                conv = np.convolve(close, weights[::-1], mode='valid')
                ma_valid = conv / w_sum

                # Initialize full array with NaNs
                ma = np.full_like(close, np.nan)
                # Fill valid values starting from period-1
                ma[period-1:] = ma_valid
            else:
                ma = np.full_like(close, np.nan)

        elif ma_method == 'generic':
            # Generic MA = average of SMA, EMA, SMMA, LWMA
            sma = pd.Series(close).rolling(window=period).mean().values
            ema = pd.Series(close).ewm(span=period, adjust=False).mean().values
            smma = pd.Series(close).ewm(alpha=1/period, adjust=False).mean().values

            lwma = np.full_like(close, np.nan)
            weights = np.arange(1, period + 1).astype(np.float64)
            w_sum = weights.sum()

            if len(close) >= period:
                conv = np.convolve(close, weights[::-1], mode='valid')
                lwma_valid = conv / w_sum
                lwma[period-1:] = lwma_valid

            # Average them. Note: sma/lwma have NaNs at the start.
            # We preserve NaNs where any component is NaN.
            ma = (sma + ema + smma + lwma) / 4.0
        else:
            # Default to EMA
            ma = pd.Series(close).ewm(span=period, adjust=False).mean().values

        # Calculate McGinley Dynamic - Vectorized

        # Shift ma by 1 to get ma[i-1] aligned with close[i]
        ma_shifted = np.roll(ma, 1)

        # The first element of shifted array is the last element (wrap around),
        # which is incorrect. We must treat it as NaN.
        ma_shifted[0] = np.nan

        # Calculate ratio: close[i] / ma[i-1]
        # Use np.divide to handle division by zero or NaN safely
        # If ma_shifted is 0 or NaN, result is NaN (or 0 if specified, but NaN is safer for further calc)
        # We handle NaN propagation naturally.

        # Handle zero division: if ma_shifted is 0, ratio becomes inf, which might be okay or not.
        # Original code: if ma_prev == 0: continue (result[i] stays 0 or NaN)
        # Here we can let it be inf, or handle it.
        # But denominator = ... + 1e-10 prevents zero division there.
        # If ratio is inf, denominator is inf, so (close - ma) / inf -> 0.
        # So result = ma + 0 = ma.
        # If ma_shifted is 0: result = 0 + (close - 0) / (inf) = 0.
        # This seems consistent with "result stays 0/NaN".

        with np.errstate(divide='ignore', invalid='ignore'):
            ratio = close / ma_shifted
            denominator = constant * period * np.power(ratio, 4) + 1e-10
            result = ma_shifted + (close - ma_shifted) / denominator

        # Explicitly set first element to NaN
        result[0] = np.nan

        return result
