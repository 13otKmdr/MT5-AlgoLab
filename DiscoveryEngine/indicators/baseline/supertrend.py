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

        # Pre-calculate basic bands (Vectorized)
        # Optimized: Calculate basic bands for the entire array at once
        basic_upper = median_price + multiplier * atr
        basic_lower = median_price - multiplier * atr

        # Initialize arrays
        upper_band = np.full_like(close, np.nan, dtype=np.float64)
        lower_band = np.full_like(close, np.nan, dtype=np.float64)
        trend = np.full_like(close, 1, dtype=np.int8)  # 1 = uptrend, -1 = downtrend
        supertrend = np.full_like(close, np.nan, dtype=np.float64)

        # Initialize with first values
        if len(close) > period:
            # Initial state
            curr_upper = basic_upper[period]
            curr_lower = basic_lower[period]
            # Default trend is 1 (uptrend) for initialization
            curr_trend = 1

            upper_band[period] = curr_upper
            lower_band[period] = curr_lower
            supertrend[period] = curr_lower
            trend[period] = 1

            # Prepare data for loop
            # Optimization: Convert to lists for faster iteration in Python
            # This avoids the overhead of NumPy scalar access in the loop
            # We iterate from period + 1 to end
            closes_list = close[period+1:].tolist()
            basic_upper_list = basic_upper[period+1:].tolist()
            basic_lower_list = basic_lower[period+1:].tolist()

            st_list = []
            ub_list = []
            lb_list = []
            trend_list = []

            # Local variables for speed
            for i in range(len(closes_list)):
                c = closes_list[i]
                bu = basic_upper_list[i]
                bl = basic_lower_list[i]

                # Determine trend direction
                if c > curr_upper:
                    curr_trend = 1
                elif c < curr_lower:
                    curr_trend = -1
                # else keep curr_trend

                # Modify bands based on trend
                if curr_trend == 1:
                    # Uptrend: lower band can only increase or stay same
                    curr_lower = max(bl, curr_lower)
                    curr_upper = bu
                    st = curr_lower
                else:
                    # Downtrend: upper band can only decrease or stay same
                    curr_upper = min(bu, curr_upper)
                    curr_lower = bl
                    st = curr_upper

                st_list.append(st)
                ub_list.append(curr_upper)
                lb_list.append(curr_lower)
                trend_list.append(curr_trend)

            # Assign results back to NumPy arrays
            slice_obj = slice(period + 1, None)
            supertrend[slice_obj] = st_list
            upper_band[slice_obj] = ub_list
            lower_band[slice_obj] = lb_list
            trend[slice_obj] = trend_list

        # Fill initial NaN values with first valid value
        # Find the index of the first non-NaN value (should be 'period')
        first_valid = period
        if 0 < first_valid < len(supertrend):
            supertrend[:first_valid] = supertrend[first_valid]
            upper_band[:first_valid] = upper_band[first_valid]
            lower_band[:first_valid] = lower_band[first_valid]

        return (supertrend, upper_band, lower_band) if calc_bands else supertrend
