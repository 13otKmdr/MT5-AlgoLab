import time
import numpy as np
import pandas as pd
from DiscoveryEngine.indicators.baseline.zlema import ZLEMA

N = 1000000
close = np.random.randn(N) + 100
period = 14

t0 = time.time()
lag = int((period - 1) / 2)
# The bug: np.roll(close, lag) correctly wraps around at the end, but lookback should be close[i - lag]
# So data = 2 * close - np.roll(close, lag) means index 0 is subtracted by index N-lag! This wraps around.
data = 2 * close - np.roll(close, lag)
pd.Series(data).ewm(span=period, adjust=False).mean().values
t1 = time.time()
print(f"ZLEMA (np.roll) calculate: {t1-t0:.6f}s")

t0 = time.time()
lag = int((period - 1) / 2)
data = 2 * close - pd.Series(close).shift(lag).fillna(close).values
pd.Series(data).ewm(span=period, adjust=False).mean().values
t1 = time.time()
print(f"ZLEMA (pd.shift) calculate: {t1-t0:.6f}s")
