import time
import numpy as np
import pandas as pd
from DiscoveryEngine.indicators.baseline.half_trend import HalfTrend

ht = HalfTrend()
N = 10000
close = np.random.randn(N) + 100
high = close + 1
low = close - 1
open_p = close.copy()
volume = close.copy()
amplitude = 2

# Original
t0 = time.time()
res1 = ht.calculate(open_p, high, low, close, volume, amplitude=amplitude)
t1 = time.time()
print(f"Original: {t1-t0:.6f}s")

# Optimized
t0 = time.time()
n = len(close)
atr = ht._atr(high, low, close, 100) / 2

# Pre-calculate rolling stats
low_series = pd.Series(low)
high_series = pd.Series(high)

# We use shift(1) equivalent by just slicing or padding, but pandas rolling is fine
# Actually the loop uses:
# low[i - amplitude + 1:i + 1] -> this is exactly rolling(window=amplitude)
low_price_arr = low_series.rolling(amplitude).min().values
high_price_arr = high_series.rolling(amplitude).max().values
low_ma_arr = low_series.rolling(amplitude).mean().values
high_ma_arr = high_series.rolling(amplitude).mean().values

up = np.zeros(n, dtype=np.float64)
down = np.zeros(n, dtype=np.float64)
trend = np.zeros(n, dtype=np.int8)  # 0 = up, 1 = down

next_trend = 0
max_low_price = np.max(low[:amplitude])
min_high_price = np.min(high[:amplitude])

for i in range(amplitude, n):
    low_price_i = low_price_arr[i]
    high_price_i = high_price_arr[i]
    low_ma = low_ma_arr[i]
    high_ma = high_ma_arr[i]

    if i > 0:
        trend[i] = trend[i - 1]
    else:
        trend[i] = 0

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
        down[i] = 0.0
    else:
        if i > 0 and trend[i - 1] != 1:
            down[i] = up[i - 1]
            down[i - 1] = down[i]
        else:
            down[i] = min(min_high_price, down[i - 1] if i > 0 else high_price_i)
        up[i] = 0.0

result = np.where(trend == 0, up, down)
result[:amplitude] = np.nan
t1 = time.time()
print(f"Optimized: {t1-t0:.6f}s")
print("Matches?", np.allclose(res1[amplitude:], result[amplitude:], equal_nan=True))
