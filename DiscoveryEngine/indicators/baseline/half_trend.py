from ..base import BaseIndicator
import numpy as np
import pandas as pd


class HalfTrend(BaseIndicator):
    """
    HalfTrend Indicator

    HalfTrend is a trend-following indicator that identifies trend direction
    and provides buy/sell signals. It uses ATR (Average True Range) and
    price patterns to determine trend changes.

    Algorithm:
    - Track highest high and lowest low over Amplitude period
    - Calculate SMA of high and low over Amplitude
    - Detect trend changes when price crosses SMA levels
    - Use ATR to create dynamic bands around trend line

    Parameters:
    - amplitude: Lookback period for high/low detection (default: 2)
    - calc_bands: If True, returns (trend, upper_band, lower_band)

    Reference: Based on Ozymandias indicator
    """

    @property
    def name(self):
        return "HALF_TREND"

    @property
    def type(self):
        return "baseline"

    @staticmethod
    def _atr(
        high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 100
    ) -> np.ndarray:
        """Calculate Average True Range"""
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(window=period, min_periods=1).mean().values

    def calculate(
        self, open_p, high, low, close, volume, amplitude=2, calc_bands=False, **kwargs
    ):
        """
        Calculate HalfTrend indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            amplitude: Lookback period (default: 2)
            calc_bands: If True, returns (trend, upper, lower)
            **kwargs: Additional parameters

        Returns:
            numpy array or tuple: HalfTrend values (and bands if calc_bands=True)
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return (
                (np.array([]), np.array([]), np.array([]))
                if calc_bands
                else np.array([])
            )

        n = len(close)

        # Edge case: insufficient data
        if n < amplitude + 1:
            nan_array = np.full_like(close, np.nan, dtype=np.float64)
            return (nan_array, nan_array, nan_array) if calc_bands else nan_array

        # Calculate ATR
        atr = self._atr(high, low, close, 100) / 2

        # Initialize arrays
        up = np.zeros(n, dtype=np.float64)
        down = np.zeros(n, dtype=np.float64)
        trend = np.zeros(n, dtype=np.int8)  # 0 = up, 1 = down
        upper_band = np.full_like(close, np.nan, dtype=np.float64)
        lower_band = np.full_like(close, np.nan, dtype=np.float64)

        # Initialize tracking variables
        next_trend = 0  # 0 = up trend, 1 = down trend
        min_high_price = high[-1]  # Start from end (reverse indexing in MQL)
        max_low_price = low[-1]

        # Process from oldest to newest (reverse of MQL indexing)
        # MQL: index 0 is newest, Python: index 0 is oldest
        # We need to reverse the logic

        # Initialize from the beginning
        max_low_price = np.max(low[:amplitude])
        min_high_price = np.min(high[:amplitude])

        # Pre-calculate rolling statistics to avoid pd.Series instantiation in loop
        # This provides a massive performance boost (O(N) instead of O(N*amplitude))
        low_prices_min = (
            pd.Series(low).rolling(window=amplitude, min_periods=amplitude).min().values
        )
        high_prices_max = (
            pd.Series(high)
            .rolling(window=amplitude, min_periods=amplitude)
            .max()
            .values
        )
        low_mas_mean = (
            pd.Series(low)
            .rolling(window=amplitude, min_periods=amplitude)
            .mean()
            .values
        )
        high_mas_mean = (
            pd.Series(high)
            .rolling(window=amplitude, min_periods=amplitude)
            .mean()
            .values
        )

        for i in range(amplitude, n):
            # Get pre-calculated values
            low_price_i = low_prices_min[i]
            high_price_i = high_prices_max[i]

            # Get SMA of high and low
            low_ma = low_mas_mean[i]
            high_ma = high_mas_mean[i]

            # Previous trend
            if i > 0:
                trend[i] = trend[i - 1]
            else:
                trend[i] = 0

            # Detect trend changes
            if next_trend == 1:  # Currently in up trend detection
                max_low_price = max(low_price_i, max_low_price)

                if high_ma < max_low_price and close[i] < low[i - 1]:
                    trend[i] = 1  # Switch to down trend
                    next_trend = 0
                    min_high_price = high_price_i

            if next_trend == 0:  # Currently in down trend detection
                min_high_price = min(high_price_i, min_high_price)

                if low_ma > min_high_price and close[i] > high[i - 1]:
                    trend[i] = 0  # Switch to up trend
                    next_trend = 1
                    max_low_price = low_price_i

            # Calculate up/down lines based on trend
            if trend[i] == 0:  # Up trend
                if i > 0 and trend[i - 1] != 0:
                    # Trend changed to up
                    up[i] = down[i - 1]
                    up[i - 1] = up[i]
                else:
                    up[i] = max(max_low_price, up[i - 1] if i > 0 else low_price_i)

                upper_band[i] = up[i]
                lower_band[i] = up[i] - atr[i]
                down[i] = 0.0

            else:  # Down trend
                if i > 0 and trend[i - 1] != 1:
                    # Trend changed to down
                    down[i] = up[i - 1]
                    down[i - 1] = down[i]
                else:
                    down[i] = min(
                        min_high_price, down[i - 1] if i > 0 else high_price_i
                    )

                upper_band[i] = down[i] + atr[i]
                lower_band[i] = down[i]
                up[i] = 0.0

        # Create result array (combine up and down)
        result = np.where(trend == 0, up, down)

        # Fill initial zeros with NaN
        result[:amplitude] = np.nan
        upper_band[:amplitude] = np.nan
        lower_band[:amplitude] = np.nan

        return (result, upper_band, lower_band) if calc_bands else result
