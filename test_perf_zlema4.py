import time
import numpy as np
import pandas as pd

N = 1000000
close = np.random.randn(N) + 100
period = 14

t0 = time.time()
lag = int((period - 1) / 2)
# Using empty_like and assignment
shifted = np.empty_like(close)
shifted[:lag] = close[0] # or close[:lag] depending on requirements
shifted[lag:] = close[:-lag]
data = 2 * close - shifted
pd.Series(data).ewm(span=period, adjust=False).mean().values
t1 = time.time()
print(f"ZLEMA (np.empty_like) calculate: {t1-t0:.6f}s")
