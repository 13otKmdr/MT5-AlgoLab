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

        # Vectorized implementation of trend logic

        # Shift SMAs to align with previous bar (i-1) matching the loop logic
        # Original: if close[i] > sma_high[i-1]
        sma_high_shifted = np.roll(sma_high, 1)
        sma_low_shifted = np.roll(sma_low, 1)

        # Mask invalid values at the beginning due to shift
        sma_high_shifted[0] = np.nan
        sma_low_shifted[0] = np.nan

        # Initialize HLV series with NaNs to allow ffill
        # We use a float array for NaNs, then cast to int if needed, but keeping as float/object for ffill is easier
        hlv_series = np.full(n, np.nan)

        # Create boolean masks for signals
        # Only consider indices >= lb (to match original loop range)
        # Note: Comparisons with NaN return False, so we don't need to explicitly check for NaNs in SMAs
        with np.errstate(invalid='ignore'):
            bullish_mask = close > sma_high_shifted
            bearish_mask = close < sma_low_shifted

        # Mask out indices < lb where signals shouldn't be generated
        valid_mask = np.arange(n) >= lb

        # Apply signals
        # Priority: bullish check first, then bearish check
        # In original loop:
        # if close > high: 1
        # elif close < low: -1
        # This means if BOTH are true (impossible if high > low), bullish wins.
        # But logically high >= low.
        # If high < low (bad data), bullish wins.
        # We can implement this by setting bearish first, then bullish (overwriting).
        # Wait, numpy boolean indexing doesn't work sequentially like that in one go if we use assignments.
        # We can use np.where or just assign.

        hlv_series[valid_mask & bearish_mask] = -1
        hlv_series[valid_mask & bullish_mask] = 1

        # Forward fill to propagate state
        # Pandas ffill is efficient
        hlv = pd.Series(hlv_series).ffill().fillna(0).values

        # Calculate SSL lines based on trend
        # if hlv == -1 (bearish): down=high, up=low
        # else:                   down=low,  up=high

        ssl_down = np.where(hlv == -1, sma_high_shifted, sma_low_shifted)
        ssl_up   = np.where(hlv == -1, sma_low_shifted, sma_high_shifted)

        # Mask initial values before lb
        ssl_down[:lb] = np.nan
        ssl_up[:lb] = np.nan

        result = ssl_up

        return (result, ssl_up, ssl_down) if calc_bands else result
