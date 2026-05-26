import numpy as np

res1 = np.load('ht_res1.npy')

from DiscoveryEngine.indicators.baseline.half_trend import HalfTrend
ht = HalfTrend()
N = 10000

# Need same seed as before for exact match? No, test_halftrend.py generated new random data. Let's just run test_indicators_baseline.py to be sure it's correct.
