import time
import numpy as np
import pandas as pd
from DiscoveryEngine.indicators.baseline.half_trend import HalfTrend

close = np.random.rand(10000)
high = close + 0.1
low = close - 0.1

start = time.time()
orig_res = HalfTrend().calculate(close, high, low, close, close, amplitude=2)
print("Time HalfTrend 10k:", time.time() - start)

class HalfTrendOpt:
    def _atr(self, high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 100) -> np.ndarray:
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(window=period, min_periods=1).mean().values

    def calculate(self, open_p, high, low, close, volume, amplitude=2, calc_bands=False, **kwargs):
        if len(close) == 0:
            return (np.array([]), np.array([]), np.array([])) if calc_bands else np.array([])
        n = len(close)
        if n < amplitude + 1:
            nan_array = np.full_like(close, np.nan, dtype=np.float64)
            return (nan_array, nan_array, nan_array) if calc_bands else nan_array

        atr = self._atr(high, low, close, 100) / 2

        up = np.zeros(n, dtype=np.float64)
        down = np.zeros(n, dtype=np.float64)
        trend = np.zeros(n, dtype=np.int8)
        upper_band = np.full_like(close, np.nan, dtype=np.float64)
        lower_band = np.full_like(close, np.nan, dtype=np.float64)

        next_trend = 0
        max_low_price = np.max(low[:amplitude])
        min_high_price = np.min(high[:amplitude])

        # Pre-calculate rolling aggregates
        low_s = pd.Series(low)
        high_s = pd.Series(high)
        low_price_arr = low_s.rolling(window=amplitude).min().values
        high_price_arr = high_s.rolling(window=amplitude).max().values
        low_ma_arr = low_s.rolling(window=amplitude).mean().values
        high_ma_arr = high_s.rolling(window=amplitude).mean().values

        for i in range(amplitude, n):
            low_price_i = low_price_arr[i]
            high_price_i = high_price_arr[i]
            low_ma = low_ma_arr[i]
            high_ma = high_ma_arr[i]

            trend[i] = trend[i - 1] if i > 0 else 0

            if next_trend == 1:
                max_low_price = max(low_price_i, max_low_price)
                if high_ma < max_low_price and close[i] < low[i - 1]:
                    trend[i] = 1
                    next_trend = 0
                    min_high_price = high_price_i

            if next_trend == 0:
                min_high_price = min(high_price_i, min_high_price)
                if low_ma > min_high_price and close[i] > high[i - 1]:
                    trend[i] = 0
                    next_trend = 1
                    max_low_price = low_price_i

            if trend[i] == 0:
                if i > 0 and trend[i - 1] != 0:
                    up[i] = down[i - 1]
                    up[i - 1] = up[i]
                else:
                    up[i] = max(max_low_price, up[i - 1] if i > 0 else low_price_i)
                upper_band[i] = up[i]
                lower_band[i] = up[i] - atr[i]
                down[i] = 0.0
            else:
                if i > 0 and trend[i - 1] != 1:
                    down[i] = up[i - 1]
                    down[i - 1] = down[i]
                else:
                    down[i] = min(min_high_price, down[i - 1] if i > 0 else high_price_i)
                upper_band[i] = down[i] + atr[i]
                lower_band[i] = down[i]
                up[i] = 0.0

        result = np.where(trend == 0, up, down)
        result[:amplitude] = np.nan
        upper_band[:amplitude] = np.nan
        lower_band[:amplitude] = np.nan

        return (result, upper_band, lower_band) if calc_bands else result

start = time.time()
opt_res = HalfTrendOpt().calculate(close, high, low, close, close, amplitude=2)
print("Time HalfTrendOpt 10k:", time.time() - start)
print("Results match:", np.allclose(orig_res[~np.isnan(orig_res)], opt_res[~np.isnan(opt_res)]))

close = np.random.rand(100000)
high = close + 0.1
low = close - 0.1
start = time.time()
HalfTrendOpt().calculate(close, high, low, close, close, amplitude=2)
print("Time HalfTrendOpt 100k:", time.time() - start)
