from ..base import BaseIndicator
import numpy as np
import pandas as pd


class ChandelierExit(BaseIndicator):
    """
    Chandelier Exit Indicator

    The Chandelier Exit is a volatility-based indicator that sets trailing
    stop-loss levels. It uses the Average True Range (ATR) to determine
    stop levels based on the highest high or lowest low over a lookback period.

    Formula:
    - ATR = Average True Range over ATR period
    - Long Exit = Highest High over Range period - ATR * Multiplier
    - Short Exit = Lowest Low over Range period + ATR * Multiplier
    - Direction switches when price crosses opposite exit

    Parameters:
    - range_period: Lookback period for high/low (default: 7)
    - atr_period: ATR calculation period (default: 9)
    - atr_multiplier: ATR multiplier for exit distance (default: 2.5)
    - shift: Shift for ATR calculation (default: 0)

    Reference: Charles LeBeau's volatility-based exit system
    """

    @property
    def name(self):
        return "CHANDELIER_EXIT"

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
        return pd.Series(tr).rolling(window=period, min_periods=1).mean().values

    def calculate(self, open_p, high, low, close, volume, range_period=7, atr_period=9, atr_multiplier=2.5, shift=0, **kwargs):
        """
        Calculate Chandelier Exit indicator.

        Args:
            open_p: Open prices array
            high: High prices array
            low: Low prices array
            close: Close prices array
            volume: Volume array (not used)
            range_period: Lookback period for high/low (default: 7)
            atr_period: ATR calculation period (default: 9)
            atr_multiplier: ATR multiplier (default: 2.5)
            shift: Shift for ATR calculation (default: 0)
            **kwargs: Additional parameters

        Returns:
            numpy array: Chandelier Exit values (trend-following stop levels)
        """
        # Edge case: empty arrays
        if len(close) == 0:
            return np.array([])

        # Edge case: insufficient data
        min_required = range_period + atr_period + shift + 1
        if len(close) < min_required:
            return np.full_like(close, np.nan, dtype=np.float64)

        n = len(close)

        # Calculate ATR
        atr = self._atr(high, low, close, atr_period)

        # Initialize arrays
        long_exit = np.full_like(close, np.nan, dtype=np.float64)
        short_exit = np.full_like(close, np.nan, dtype=np.float64)
        direction = np.zeros(n, dtype=np.int8)  # 1 = long, -1 = short
        result = np.full_like(close, np.nan, dtype=np.float64)

        # Vectorized calculations for highest high and lowest low
        window_size = range_period + shift
        if window_size > 0:
            highest_high_arr = pd.Series(high).rolling(window=window_size).max().values.copy()
            lowest_low_arr = pd.Series(low).rolling(window=window_size).min().values.copy()
        else:
            highest_high_arr = high.copy()
            lowest_low_arr = low.copy()

        # Pre-calculate shifted ATR
        if shift > 0:
            atr_shifted = np.roll(atr, shift)
            atr_shifted[:shift] = np.nan
        elif shift < 0:
            atr_shifted = np.roll(atr, shift)
            atr_shifted[shift:] = np.nan
        else:
            atr_shifted = atr

        # Vectorize the long_exit and short_exit calculation
        start_calc_idx = range_period + shift
        if start_calc_idx < n:
            # Create a boolean mask for indices where we should calculate exits
            valid_mask = np.arange(n) >= start_calc_idx
            valid_mask &= (np.arange(n) >= shift)

            # Vectorized assignment
            long_exit[valid_mask] = highest_high_arr[valid_mask] - atr_shifted[valid_mask] * atr_multiplier
            short_exit[valid_mask] = lowest_low_arr[valid_mask] + atr_shifted[valid_mask] * atr_multiplier

        # Determine direction and final exit values
        # Start from first valid position
        start_idx = range_period + shift + 1

        if start_idx < n:
            # Initial direction
            if close[start_idx] > short_exit[start_idx - 1]:
                direction[start_idx] = 1
            elif close[start_idx] < long_exit[start_idx - 1]:
                direction[start_idx] = -1
            else:
                direction[start_idx] = 1  # Default to long

            for i in range(start_idx + 1, n):
                if np.isnan(long_exit[i]) or np.isnan(short_exit[i]):
                    continue

                # Previous direction
                prev_dir = direction[i - 1]

                # Determine direction
                if close[i] > short_exit[i - 1]:
                    direction[i] = 1
                elif close[i] < long_exit[i - 1]:
                    direction[i] = -1
                else:
                    direction[i] = prev_dir

                # Apply exit modification based on direction
                if direction[i] > 0:
                    # Long direction: long exit can only increase
                    if long_exit[i] < long_exit[i - 1]:
                        long_exit[i] = long_exit[i - 1]
                    result[i] = long_exit[i]
                else:
                    # Short direction: short exit can only decrease
                    if short_exit[i] > short_exit[i - 1]:
                        short_exit[i] = short_exit[i - 1]
                    result[i] = short_exit[i]

        return result
