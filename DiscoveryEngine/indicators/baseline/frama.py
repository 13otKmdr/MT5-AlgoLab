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
    - FRAMA[i] = Alpha * Price[i] + (1 - Alpha) * FRAMA[i+1]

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

        # Edge case: single value
        if len(price) < 2 * period:
            return np.full_like(price, np.nan, dtype=np.float64)

        # Initialize result array
        result = np.full_like(price, np.nan, dtype=np.float64)

        # Initialize FRAMA with first price
        result[2 * period] = price[2 * period]

        # Calculate FRAMA for each bar (from oldest to newest in Python indexing)
        # MT5 uses reverse indexing (newest=0), Python uses (newest=-1)
        # We need to go from start (oldest) to end (newest)
        for i in range(2 * period - 1, -1, -1):
            # Get high and low over periods (Python indexing: we look forward from position i)
            if i + period < len(high):
                # N1: range over [i, i+period]
                hi1 = np.max(high[i:i + period + 1])
                lo1 = np.min(low[i:i + period + 1])

                # N2: range over [i+period, i+2*period]
                if i + 2 * period < len(high):
                    hi2 = np.max(high[i + period:i + 2 * period + 1])
                    lo2 = np.min(low[i + period:i + 2 * period + 1])
                else:
                    hi2 = hi1
                    lo2 = lo1

                # N3: range over [i, i+2*period]
                hi3 = np.max(high[i:i + 2 * period + 1])
                lo3 = np.min(low[i:i + 2 * period + 1])

                # Calculate ranges
                N1 = (hi1 - lo1) / period
                N2 = (hi2 - lo2) / period
                N3 = (hi3 - lo3) / (2.0 * period)

                # Add small epsilon to prevent log(0)
                epsilon = 1e-10
                N1 = max(N1, epsilon)
                N2 = max(N2, epsilon)
                N3 = max(N3, epsilon)

                # Calculate fractal dimension
                D = (np.log(N1 + N2) - np.log(N3)) / np.log(2.0)

                # Calculate alpha (smoothing factor)
                alpha = np.exp(-4.6 * (D - 1.0))

                # Clamp alpha to valid range [0, 1]
                alpha = max(0.0, min(1.0, alpha))

                # Calculate FRAMA
                if i + 1 < len(result) and not np.isnan(result[i + 1]):
                    result[i] = alpha * price[i] + (1 - alpha) * result[i + 1]
                else:
                    result[i] = price[i]
            else:
                result[i] = price[i]

        return result
