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

t0 = time.time()
# The slow part is inside the loop
low_series = pd.Series(low)
high_series = pd.Series(high)

# We can precalculate the rolling min, max, and mean
low_price_arr = low_series.rolling(amplitude).min().values
high_price_arr = high_series.rolling(amplitude).max().values
low_ma_arr = low_series.rolling(amplitude).mean().values
high_ma_arr = high_series.rolling(amplitude).mean().values
t1 = time.time()
print(f"Precalc time: {t1-t0:.6f}s")
