from ..base import BaseIndicator
import numpy as np
import pandas as pd


class FRAMA(BaseIndicator):
    """
    Fractal Adaptive Moving Average (FRAMA)

    FRAMA is an adaptive moving average that adjusts its smoothing based on the
    fractal dimension of the price series. It becomes faster in trending markets
    and slower in ranging markets.

    Formula:
    - Calculate N1, N2, N3 (ranges over different periods)
    - D = (log(N1+N2) - log(N3)) / log(2)
    - Alpha = exp(-4.6 * (D - 1))
    - FRAMA[i] = Alpha * Price[i] + (1 - Alpha) * FRAMA[i-1]

    Parameters:
    - period: Lookback period for fractal dimension calculation (default: 10)
    - price_type: Price type to use (0=close, 1=open, 2=high, 3=low, 4=median, 5=typical, 6=weighted)

    Reference: John Ehlers, "Fractal Adaptive Moving Average"
    """

    @property
    def name(self):
        return "FRAMA"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, period=10, price_type=0, **kwargs):
        """
        Calculate FRAMA indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            period: Lookback period (default: 10)
            price_type: Price type (0=close, 1=open, 2=high, 3=low, 4=median, 5=typical, 6=weighted)
            **kwargs: Additional parameters

        Returns:
            numpy array: FRAMA values
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        # Select price based on price_type
        if price_type == 0:
            price = close
        elif price_type == 1:
            price = open_p
        elif price_type == 2:
            price = high
        elif price_type == 3:
            price = low
        elif price_type == 4:
            price = (high + low) / 2
        elif price_type == 5:
            price = (high + low + close) / 3
        elif price_type == 6:
            price = (high + low + 2 * close) / 4
        else:
            price = close

        # Ensure inputs are float64 for precision
        high = high.astype(np.float64)
        low = low.astype(np.float64)
        price = price.astype(np.float64)

        # Edge case: not enough data
        if len(price) < 2 * period:
            return np.full_like(price, np.nan)

        # Vectorized calculation of Fractal Dimension components
        # Convert to pandas Series for efficient rolling window operations
        high_s = pd.Series(high)
        low_s = pd.Series(low)

        # N1: Range over period T ending at i
        # N1 = (Highest(High, T) - Lowest(Low, T)) / T
        n1_high = high_s.rolling(window=period).max()
        n1_low = low_s.rolling(window=period).min()
        n1 = (n1_high - n1_low) / period

        # N2: Range over period T ending at i-T (calculated as N1 shifted by T)
        n2 = n1.shift(period)

        # N3: Range over period 2T ending at i
        # N3 = (Highest(High, 2T) - Lowest(Low, 2T)) / 2T
        n3_high = high_s.rolling(window=2 * period).max()
        n3_low = low_s.rolling(window=2 * period).min()
        n3 = (n3_high - n3_low) / (2 * period)

        # Add epsilon to prevent log(0)
        epsilon = 1e-10
        n1 = n1.replace(0, epsilon)
        n2 = n2.replace(0, epsilon)
        n3 = n3.replace(0, epsilon)

        # Calculate Fractal Dimension D
        # D = (log(N1 + N2) - log(N3)) / log(2)
        # Using numpy vectorized operations
        n1_arr = n1.values
        n2_arr = n2.values
        n3_arr = n3.values

        # Initialize result arrays
        # Note: Calculation starts being valid at index 2*period - 1
        # because N2 requires data from i-2*period+1 to i-period

        # Suppress divide by zero warnings for log(0) cases (handled by epsilon but just in case)
        with np.errstate(divide='ignore', invalid='ignore'):
            d = (np.log(n1_arr + n2_arr) - np.log(n3_arr)) / np.log(2.0)

        # Calculate Alpha
        # Alpha = exp(-4.6 * (D - 1))
        alpha = np.exp(-4.6 * (d - 1.0))

        # Clamp alpha to [0.01, 1.0] (Standard Ehlers implementation often clamps to 0.01 to avoid stagnation)
        # The previous code clamped to [0, 1]. I'll stick to [0.01, 1.0] for safety unless 0 is desired.
        # Actually previous code: alpha = max(0.0, min(1.0, alpha))
        # Let's use [0.01, 1.0] to prevent freezing, as per typical FRAMA implementations.
        alpha = np.clip(alpha, 0.01, 1.0)

        # Recursive calculation
        # FRAMA[i] = Alpha[i] * Price[i] + (1 - Alpha[i]) * FRAMA[i-1]

        result = np.full_like(price, np.nan)

        # Initialization
        # The first valid alpha is at index 2*period - 1.
        # We can initialize FRAMA at that point with the price.
        start_idx = 2 * period - 1

        if start_idx < len(price):
            result[start_idx] = price[start_idx]

            # Use a loop for the recursive part
            # This is O(N) but minimal operations inside
            for i in range(start_idx + 1, len(price)):
                a = alpha[i]
                if np.isnan(a):
                    # Fallback if alpha is NaN (should not happen after start_idx)
                    result[i] = result[i-1]
                else:
                    result[i] = a * price[i] + (1 - a) * result[i-1]

        return result
