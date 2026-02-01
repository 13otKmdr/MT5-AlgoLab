
import numpy as np

def detect_crossover(data):
    signals = np.zeros_like(data)
    for i in range(1, len(data)):
        if data[i-1] <= 0 and data[i] > 0: signals[i] = 1
        elif data[i-1] >= 0 and data[i] < 0: signals[i] = -1
    return signals

def test():
    # test_bullish_crossover
    data = np.array([0.0, -0.5, -0.2, 0.1, 0.5, 0.3])
    result = detect_crossover(data)
    print("Bullish test:", result, "Sum:", np.sum(result))

    # test_bearish_crossover
    data = np.array([0.0, 0.5, 0.2, -0.1, -0.5, -0.3])
    result = detect_crossover(data)
    print("Bearish test:", result, "Sum:", np.sum(result))

test()
