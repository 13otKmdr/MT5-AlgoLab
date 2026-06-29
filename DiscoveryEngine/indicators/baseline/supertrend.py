from ..base import BaseIndicator
import numpy as np
import pandas as pd


class SuperTrend(BaseIndicator):
    """
    SuperTrend Indicator

    SuperTrend is a trend-following indicator that uses ATR (Average True Range)
    to create dynamic support/resistance bands. It provides clear buy/sell signals
    based on price crossing the bands.

    Formula:
    - ATR[i] = Average True Range over period
    - Basic Upper Band = (High + Low) / 2 + Multiplier * ATR
    - Basic Lower Band = (High + Low) / 2 - Multiplier * ATR
    - Final bands are modified based on trend direction
    - Trend changes when price crosses bands

    Parameters:
    - period: ATR period (default: 10)
    - multiplier: ATR multiplier for band width (default: 3.0)
    - calc_bands: If True, returns tuple of (trend, upper_band, lower_band)
                  If False, returns only trend line value (default: False)

    Reference: Original SuperTrend by Jason Robinson
    """

    @property
    def name(self):
        return "SUPERTREND"

    @property
    def type(self):
        return "baseline"

    @staticmethod
    def _atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate Average True Range"""
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period, min_periods=1).mean().values

    def calculate(self, open_p, high, low, close, volume, period=10, multiplier=3.0, calc_bands=False, **kwargs):
        """
        Calculate SuperTrend indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            period: ATR period (default: 10)
            multiplier: ATR multiplier (default: 3.0)
            calc_bands: If True, returns (trend, upper, lower). If False, returns trend only.
            **kwargs: Additional parameters

        Returns:
            numpy array or tuple: SuperTrend values (and bands if calc_bands=True)
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return (np.array([]), np.array([]), np.array([])) if calc_bands else np.array([])

        # Edge case: insufficient data
        if len(close) < period:
            nan_array = np.full_like(close, np.nan, dtype=np.float64)
            return (nan_array, nan_array, nan_array) if calc_bands else nan_array

        # Calculate ATR
        atr = self._atr(high, low, close, period)

        # Calculate median price
        median_price = (high + low) / 2.0

        # Initialize arrays
        upper_band = np.full_like(close, np.nan, dtype=np.float64)
        lower_band = np.full_like(close, np.nan, dtype=np.float64)
        trend = np.full_like(close, 1, dtype=np.int8)  # 1 = uptrend, -1 = downtrend
        supertrend = np.full_like(close, np.nan, dtype=np.float64)

        # Initialize with first values
        if len(close) > period:
            # We can vectorize basic band calculation
            basic_upper = median_price + multiplier * atr
            basic_lower = median_price - multiplier * atr

            upper_band[period:] = basic_upper[period:]
            lower_band[period:] = basic_lower[period:]

            # Reset the initial state
            supertrend[period] = lower_band[period]
            trend[period] = 1

            for i in range(period + 1, len(close)):
                # Get previous values
                prev_trend = trend[i - 1]
                prev_upper = upper_band[i - 1]
                prev_lower = lower_band[i - 1]

                # Determine trend direction
                if close[i] > prev_upper:
                    current_trend = 1
                elif close[i] < prev_lower:
                    current_trend = -1
                else:
                    current_trend = prev_trend

                trend[i] = current_trend

                # Modify bands based on trend
                if current_trend == 1:
                    # Uptrend: lower band can only increase
                    lower_band[i] = max(lower_band[i], prev_lower)
                    supertrend[i] = lower_band[i]
                else:
                    # Downtrend: upper band can only decrease
                    upper_band[i] = min(upper_band[i], prev_upper)
                    supertrend[i] = upper_band[i]

        # Fill initial NaN values with first valid value
        first_valid = np.argmax(~np.isnan(supertrend))
        if first_valid > 0:
            supertrend[:first_valid] = supertrend[first_valid]
            upper_band[:first_valid] = upper_band[first_valid]
            lower_band[:first_valid] = lower_band[first_valid]

        return (supertrend, upper_band, lower_band) if calc_bands else supertrend
