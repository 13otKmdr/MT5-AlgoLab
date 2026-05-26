import time
import numpy as np
from DiscoveryEngine.indicators.baseline.half_trend import HalfTrend

ht = HalfTrend()
N = 10000
close = np.random.randn(N) + 100
high = close + 1
low = close - 1
open_p = close.copy()
volume = close.copy()

t0 = time.time()
res1 = ht.calculate(open_p, high, low, close, volume, amplitude=2)
t1 = time.time()
print(f"Original calculate time: {t1-t0:.6f}s")
np.save('ht_res1.npy', res1)
