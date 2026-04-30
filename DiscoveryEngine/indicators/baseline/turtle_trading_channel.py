from ..base import BaseIndicator
import numpy as np
import pandas as pd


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
        if len(close) <= trade_period:
            nan_array = np.full_like(close, np.nan, dtype=np.float64)
            result = (nan_array, nan_array, nan_array, nan_array, nan_array)
            return result if calc_bands else result[0]

        high_series = pd.Series(high)
        low_series = pd.Series(low)

        # Optimize: Vectorized C-backed operations replace O(N*K) slicing
        upper_channel = high_series.rolling(window=trade_period, min_periods=1).max().values.copy()
        lower_channel = low_series.rolling(window=trade_period, min_periods=1).min().values.copy()

        long_stop = low_series.rolling(window=stop_period, min_periods=1).min().values.copy()
        short_stop = high_series.rolling(window=stop_period, min_periods=1).max().values.copy()

        trend = np.full_like(close, 0, dtype=np.int8)

        long_signal = np.zeros_like(close, dtype=bool)
        short_signal = np.zeros_like(close, dtype=bool)

        # Determine signals
        # Breakout to long/short conditionally calculated after trade_period
        idx = slice(trade_period + 1, len(close))
        long_signal[idx] = (close[idx] > upper_channel[idx]) | (strict & (high[idx] > upper_channel[idx]))
        short_signal[idx] = (close[idx] < lower_channel[idx]) | (strict & (low[idx] < lower_channel[idx]))

        # State machine processing
        for i in range(trade_period + 1, len(close)):
            prev_trend = trend[i - 1]
            current_trend = prev_trend

            if prev_trend != 1 and long_signal[i]:
                current_trend = 1
            elif prev_trend != -1 and short_signal[i]:
                current_trend = -1

            trend[i] = current_trend

        # Set channel value based on trend
        channel_value = np.where(trend == 1, lower_channel,
                        np.where(trend == -1, upper_channel,
                        (upper_channel + lower_channel) / 2.0))

        # Fill initial values to match original implementation
        upper_channel[:trade_period] = np.nan
        lower_channel[:trade_period] = np.nan
        long_stop[:trade_period] = np.nan
        short_stop[:trade_period] = np.nan
        channel_value[:trade_period] = np.nan

        first_valid = trade_period
        if first_valid < len(close):
            channel_value[trade_period] = (upper_channel[trade_period] + lower_channel[trade_period]) / 2.0

        if first_valid > 0:
            channel_value[:first_valid] = close[:first_valid]
            upper_channel[:first_valid] = upper_channel[first_valid]
            lower_channel[:first_valid] = lower_channel[first_valid]
            long_stop[:first_valid] = long_stop[first_valid]
            short_stop[:first_valid] = short_stop[first_valid]

        return (channel_value, upper_channel, lower_channel, long_stop, short_stop) if calc_bands else channel_value
