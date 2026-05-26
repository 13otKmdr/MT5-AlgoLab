import numpy as np
import pandas as pd
from DiscoveryEngine.indicators.baseline.zlema import ZLEMA

z = ZLEMA()

close = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], dtype=float)
period = 5

res1 = z.calculate(close, close, close, close, close, period=period)

lag = int((period - 1) / 2)
# With mask
data2 = 2 * close - np.roll(close, lag)
data2[:lag] = close[:lag]
res2 = pd.Series(data2).ewm(span=period, adjust=False).mean().values

print("Original res1:", res1)
print("Masked res2:  ", res2)
