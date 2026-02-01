from ..base import BaseIndicator
import numpy as np
import pandas as pd


class SSLChannel(BaseIndicator):
    """
    SSL Channel (Semi-Supervised Learning Channel)

    The SSL Channel is a trend-following indicator that uses moving averages
    of high and low prices to create a channel. The channel lines switch
    roles based on trend direction.

    Algorithm:
    - Calculate SMA of HIGH and LOW over Lb period
    - Determine trend direction (Hlv): +1 for bullish, -1 for bearish
    - When Close > SMA(HIGH): bullish trend
    - When Close < SMA(LOW): bearish trend
    - In bullish trend: SSL down = SMA(HIGH), SSL up = SMA(LOW)
    - In bearish trend: SSL down = SMA(LOW), SSL up = SMA(HIGH)

    Parameters:
    - lb: Lookback period for moving averages (default: 10)

    Reference: Initial SSL by Kalenzo, chart version by mladen
    """

    @property
    def name(self):
        return "SSL_CHANNEL"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, lb=10, calc_bands=False, **kwargs):
        """
        Calculate SSL Channel indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            lb: Lookback period (default: 10)
            calc_bands: If True, returns (channel, upper_band, lower_band)
            **kwargs: Additional parameters

        Returns:
            numpy array or tuple: SSL Channel values (and bands if calc_bands=True)
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return (np.array([]), np.array([]), np.array([])) if calc_bands else np.array([])

        n = len(close)

        # Edge case: insufficient data
        if n < lb + 1:
            nan_array = np.full_like(close, np.nan, dtype=np.float64)
            return (nan_array, nan_array, nan_array) if calc_bands else nan_array

        # Calculate SMAs of HIGH and LOW
        sma_high = pd.Series(high).rolling(window=lb, min_periods=lb).mean().values
        sma_low = pd.Series(low).rolling(window=lb, min_periods=lb).mean().values

        # Initialize arrays
        ssl_up = np.full_like(close, np.nan, dtype=np.float64)
        ssl_down = np.full_like(close, np.nan, dtype=np.float64)
        hlv = np.zeros(n, dtype=np.int8)  # High/Low value: +1 bullish, -1 bearish
        result = np.full_like(close, np.nan, dtype=np.float64)

        # Calculate SSL Channel for each bar
        for i in range(lb, n):
            # Determine trend direction
            if i > 0:
                hlv[i] = hlv[i - 1]

            # Check for trend change
            # Use previous bar's SMA values (like in MQL code: i+1 index)
            if i >= lb:
                if close[i] > sma_high[i - 1]:
                    hlv[i] = 1  # Bullish
                elif close[i] < sma_low[i - 1]:
                    hlv[i] = -1  # Bearish

            # Set SSL channel lines based on trend
            if hlv[i] == -1:  # Bearish trend
                ssl_down[i] = sma_high[i - 1] if i >= lb else np.nan
                ssl_up[i] = sma_low[i - 1] if i >= lb else np.nan
            else:  # Bullish trend
                ssl_down[i] = sma_low[i - 1] if i >= lb else np.nan
                ssl_up[i] = sma_high[i - 1] if i >= lb else np.nan

            # Result is the upper line (trend-following)
            result[i] = ssl_up[i]

        # Fill initial NaN values
        result[:lb] = np.nan

        return (result, ssl_up, ssl_down) if calc_bands else result
