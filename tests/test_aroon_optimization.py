
import unittest
import numpy as np
from execution.indicators_library import IndicatorLibrary

class TestAroonOptimization(unittest.TestCase):
    def reference_aroon(self, high: np.ndarray, low: np.ndarray, period: int = 14) -> np.ndarray:
        """Original Aroon implementation (slow reference)"""
        aroon_up = np.zeros(len(high))
        aroon_down = np.zeros(len(low))

        for i in range(period, len(high)):
            high_window = high[i - period + 1:i + 1]
            low_window = low[i - period + 1:i + 1]

            periods_since_high = period - 1 - np.argmax(high_window)
            periods_since_low = period - 1 - np.argmin(low_window)

            aroon_up[i] = ((period - periods_since_high) / period) * 100
            aroon_down[i] = ((period - periods_since_low) / period) * 100

        return aroon_up - aroon_down

    def test_random_data(self):
        np.random.seed(42)
        N = 1000
        high = np.random.rand(N) * 100
        low = high - np.random.rand(N) * 10
        period = 14

        expected = self.reference_aroon(high, low, period)
        actual = IndicatorLibrary.aroon(high, low, period)

        np.testing.assert_allclose(actual, expected, err_msg="Aroon results mismatch on random data")

    def test_trend_up(self):
        N = 100
        # Strictly increasing
        high = np.arange(N, dtype=float)
        low = np.arange(N, dtype=float) - 1
        period = 10

        # In a strictly increasing series:
        # High is always at the end of the window (index period-1).
        # periods_since_high = 0.
        # Aroon Up = 100.
        # Low is always at the start of the window (index 0).
        # periods_since_low = period - 1.
        # Aroon Down = (1/period) * 100.
        # Result = 100 - (100/period).

        expected = self.reference_aroon(high, low, period)
        actual = IndicatorLibrary.aroon(high, low, period)

        np.testing.assert_allclose(actual, expected, err_msg="Aroon results mismatch on uptrend")

    def test_trend_down(self):
        N = 100
        # Strictly decreasing
        high = np.arange(N, 0, -1, dtype=float)
        low = high - 1
        period = 10

        expected = self.reference_aroon(high, low, period)
        actual = IndicatorLibrary.aroon(high, low, period)

        np.testing.assert_allclose(actual, expected, err_msg="Aroon results mismatch on downtrend")

    def test_short_data(self):
        # Data shorter than period
        high = np.array([10, 11, 12])
        low = np.array([9, 10, 11])
        period = 14

        expected = self.reference_aroon(high, low, period)
        actual = IndicatorLibrary.aroon(high, low, period)

        # Should be all zeros
        np.testing.assert_allclose(actual, expected, err_msg="Aroon results mismatch on short data")
        np.testing.assert_array_equal(actual, np.zeros_like(actual))

if __name__ == '__main__':
    unittest.main()
