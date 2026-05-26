import time
import numpy as np
import pandas as pd
from DiscoveryEngine.indicators.baseline.zlema import ZLEMA

N = 1000000
close = np.random.randn(N) + 100
period = 14

t0 = time.time()
lag = int((period - 1) / 2)
# np.roll approach
data1 = 2 * close - np.roll(close, lag)
data1[:lag] = close[:lag]
pd.Series(data1).ewm(span=period, adjust=False).mean().values
t1 = time.time()
print(f"ZLEMA (np.roll + mask) calculate: {t1-t0:.6f}s")

t0 = time.time()
lag = int((period - 1) / 2)
# np.pad approach
shifted = np.pad(close, (lag, 0), mode='edge')[:-lag]
data2 = 2 * close - shifted
pd.Series(data2).ewm(span=period, adjust=False).mean().values
t1 = time.time()
print(f"ZLEMA (np.pad) calculate: {t1-t0:.6f}s")
