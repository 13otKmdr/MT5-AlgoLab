import time
import numpy as np
import pandas as pd

N = 1000000
close = np.random.randn(N) + 100
period = 14

t0 = time.time()
lag = int((period - 1) / 2)
# Use np.pad instead of pd.shift
shifted = np.pad(close, (lag, 0), mode='edge')[:-lag]
data = 2 * close - shifted
pd.Series(data).ewm(span=period, adjust=False).mean().values
t1 = time.time()
print(f"ZLEMA (np.pad) calculate: {t1-t0:.6f}s")
