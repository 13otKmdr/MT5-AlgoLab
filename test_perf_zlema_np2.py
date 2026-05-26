import time
import numpy as np
import pandas as pd

N = 1000000
close = np.random.randn(N) + 100
period = 14

t0 = time.time()
lag = int((period - 1) / 2)
# np.roll has look-ahead bias if we do not mask the first `lag` values!
# Wait, rolling forward by lag means close[i-lag] goes to index i.
# So np.roll(close, lag) is shifting right, which is the same as close[i-lag], EXCEPT for the first lag elements, which are from the end of the array!
data = 2 * close - np.roll(close, lag)
# FIX: mask the wrapped around part
data[:lag] = close[:lag]
pd.Series(data).ewm(span=period, adjust=False).mean().values
t1 = time.time()
print(f"ZLEMA (np.roll + mask) calculate: {t1-t0:.6f}s")
