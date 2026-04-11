from ..base import BaseIndicator
import numpy as np


class TurtleTradingChannel(BaseIndicator):
    """
    Turtle Trading Channel

    The Turtle Trading Channel is based on the famous Turtle Trading system.
    It uses Donchian channels to identify trend breakouts. The system enters
    long when price breaks above the highest high of the trade period, and
    enters short when price breaks below the lowest low.

    Formula:
    - Upper Channel = Highest High over TradePeriod
    - Lower Channel = Lowest Low over TradePeriod
    - Long Stop = Lowest Low over StopPeriod
    - Short Stop = Highest High over StopPeriod

    Parameters:
    - trade_period: Period for trading channel (default: 20)
    - stop_period: Period for stop loss channel (default: 10)
    - strict: If True, requires strict breakout with high/low (default: False)
    - calc_bands: If True, returns tuple of (trend, upper, lower, long_stop, short_stop)

    Reference: Original Turtle Trading system by Richard Dennis
    """

    @property
    def name(self):
        return "TURTLE_TRADING_CHANNEL"

    @property
    def type(self):
        return "baseline"

    def calculate(self, open_p, high, low, close, volume, trade_period=20, stop_period=10,
                  strict=False, calc_bands=False, **kwargs):
        """
        Calculate Turtle Trading Channel indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            trade_period: Period for trading channel (default: 20)
            stop_period: Period for stop loss (default: 10)
            strict: If True, requires strict breakout (default: False)
            calc_bands: If True, returns all bands
            **kwargs: Additional parameters

        Returns:
            numpy array or tuple: Channel values
        """
        # Edge case: empty arrays
        if len(close) == 0:
            result = (np.array([]), np.array([]), np.array([]), np.array([]), np.array([]))
            return result if calc_bands else result[0]

        # Edge case: insufficient data
        if len(close) < trade_period:
            nan_array = np.full_like(close, np.nan, dtype=np.float64)
            result = (nan_array, nan_array, nan_array, nan_array, nan_array)
            return result if calc_bands else result[0]

        # Initialize arrays
        upper_channel = np.full_like(close, np.nan, dtype=np.float64)
        lower_channel = np.full_like(close, np.nan, dtype=np.float64)
        long_stop = np.full_like(close, np.nan, dtype=np.float64)
        short_stop = np.full_like(close, np.nan, dtype=np.float64)
        trend = np.full_like(close, 0, dtype=np.int8)  # 1 = long, -1 = short
        channel_value = np.full_like(close, np.nan, dtype=np.float64)

        import pandas as pd

        # Vectorized calculation using pandas rolling for ~70x speedup
        # Use .copy() to ensure array mutability when inserting initial NaNs
        upper_channel = pd.Series(high).rolling(window=trade_period, min_periods=1).max().values.copy()
        lower_channel = pd.Series(low).rolling(window=trade_period, min_periods=1).min().values.copy()
        long_stop = pd.Series(low).rolling(window=stop_period, min_periods=1).min().values.copy()
        short_stop = pd.Series(high).rolling(window=stop_period, min_periods=1).max().values.copy()

        # The original logic begins assigning at index `trade_period`
        upper_channel[:trade_period] = np.nan
        lower_channel[:trade_period] = np.nan
        long_stop[:trade_period] = np.nan
        short_stop[:trade_period] = np.nan

        if strict:
            long_signal = (close > upper_channel) | (high > upper_channel)
            short_signal = (close < lower_channel) | (low < lower_channel)
        else:
            long_signal = close > upper_channel
            short_signal = close < lower_channel

        # Breakouts are only checked for i > trade_period
        long_signal[:trade_period + 1] = False
        short_signal[:trade_period + 1] = False

        # Vectorized trend propagation
        signal_values = np.where(long_signal, 1, np.where(short_signal, -1, 0))
        trend = np.zeros_like(close, dtype=np.int8)

        nz_indices = np.nonzero(signal_values)[0]
        if len(nz_indices) > 0:
            trend[nz_indices] = signal_values[nz_indices]
            # Use pandas ffill to propagate trend values efficiently
            trend_series = pd.Series(np.where(trend != 0, trend, np.nan))
            trend = trend_series.ffill().fillna(0).values.astype(np.int8)

        channel_value = np.where(trend == 1, lower_channel,
                         np.where(trend == -1, upper_channel,
                                  (upper_channel + lower_channel) / 2))

        # Replicate initial NaN/fallback behavior of original code
        channel_value[:trade_period] = np.nan

        # First valid index for channel_value is trade_period
        first_valid = trade_period
        if 0 < first_valid < len(close):
            channel_value[:first_valid] = close[:first_valid]
            upper_channel[:first_valid] = upper_channel[first_valid]
            lower_channel[:first_valid] = lower_channel[first_valid]
            long_stop[:first_valid] = long_stop[first_valid]
            short_stop[:first_valid] = short_stop[first_valid]

        return (channel_value, upper_channel, lower_channel, long_stop, short_stop) if calc_bands else channel_value
