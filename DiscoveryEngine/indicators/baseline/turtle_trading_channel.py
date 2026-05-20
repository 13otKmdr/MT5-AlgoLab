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

    def calculate(
        self,
        open_p,
        high,
        low,
        close,
        volume,
        trade_period=20,
        stop_period=10,
        strict=False,
        calc_bands=False,
        **kwargs
    ):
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
            result = (
                np.array([]),
                np.array([]),
                np.array([]),
                np.array([]),
                np.array([]),
            )
            return result if calc_bands else result[0]

        # Edge case: insufficient data
        if len(close) < trade_period:
            nan_array = np.full_like(close, np.nan, dtype=np.float64)
            result = (nan_array, nan_array, nan_array, nan_array, nan_array)
            return result if calc_bands else result[0]

        import pandas as pd

        # Use rolling window for min/max channels to avoid O(N*K) slicing loop
        high_s = pd.Series(high, dtype=np.float64)
        low_s = pd.Series(low, dtype=np.float64)

        upper_channel = (
            high_s.rolling(window=trade_period, min_periods=1).max().values.copy()
        )
        lower_channel = (
            low_s.rolling(window=trade_period, min_periods=1).min().values.copy()
        )
        long_stop = low_s.rolling(window=stop_period, min_periods=1).min().values.copy()
        short_stop = (
            high_s.rolling(window=stop_period, min_periods=1).max().values.copy()
        )

        # Original code leaves indices < trade_period as NaN until the final fill
        upper_channel[:trade_period] = np.nan
        lower_channel[:trade_period] = np.nan
        long_stop[:trade_period] = np.nan
        short_stop[:trade_period] = np.nan

        trend = np.full_like(close, 0, dtype=np.int8)  # 1 = long, -1 = short
        channel_value = np.full_like(close, np.nan, dtype=np.float64)

        # Trend calculation requires iteration due to path dependency
        for i in range(trade_period, len(close)):
            # Determine trend direction (0 = neutral initially)
            if i > trade_period:
                prev_trend = trend[i - 1]

                # Check for breakout signals
                if prev_trend != 1:  # Not already long
                    # Breakout to long: close > upper_channel or high > upper_channel (if strict)
                    if (close[i] > upper_channel[i]) or (
                        strict and high[i] > upper_channel[i]
                    ):
                        trend[i] = 1

                if prev_trend != -1:  # Not already short
                    # Breakout to short: close < lower_channel or low < lower_channel (if strict)
                    if (close[i] < lower_channel[i]) or (
                        strict and low[i] < lower_channel[i]
                    ):
                        trend[i] = -1

                # Preserve trend if no breakout
                if trend[i] == 0 and prev_trend != 0:
                    trend[i] = prev_trend

            # Set channel value based on trend
            if trend[i] == 1:
                channel_value[i] = lower_channel[i]
            elif trend[i] == -1:
                channel_value[i] = upper_channel[i]
            else:
                # Neutral - use middle
                channel_value[i] = (upper_channel[i] + lower_channel[i]) / 2

        # Fill initial NaN values
        first_valid = np.argmax(~np.isnan(channel_value))
        if first_valid > 0:
            channel_value[:first_valid] = close[:first_valid]
            upper_channel[:first_valid] = upper_channel[first_valid]
            lower_channel[:first_valid] = lower_channel[first_valid]
            long_stop[:first_valid] = long_stop[first_valid]
            short_stop[:first_valid] = short_stop[first_valid]

        return (
            (channel_value, upper_channel, lower_channel, long_stop, short_stop)
            if calc_bands
            else channel_value
        )
