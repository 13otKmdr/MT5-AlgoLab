import time
import numpy as np
from DiscoveryEngine.indicators.baseline.zlema import ZLEMA

z = ZLEMA()

N = 1000000
close = np.random.randn(N) + 100

t0 = time.time()
z.calculate(close, close, close, close, close, period=14)
t1 = time.time()
print(f"ZLEMA calculate: {t1-t0:.6f}s")
