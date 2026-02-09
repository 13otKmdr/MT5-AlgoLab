import time
import numpy as np
import pandas as pd
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from DiscoveryEngine.indicators.baseline.hull_ma import HullMA

def benchmark():
    N = 100_000
    prices = np.random.rand(N)
    period = 100

    indicator = HullMA()

    print(f"Benchmarking HullMA with N={N}, period={period}...")
    start_time = time.time()
    # open, high, low, close, volume
    result = indicator.calculate(None, None, None, prices, None, period=period)
    end_time = time.time()

    print(f"Execution time: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    benchmark()
