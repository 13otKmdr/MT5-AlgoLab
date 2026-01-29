
import unittest
import numpy as np
import pandas as pd
from execution.indicators_library import IndicatorLibrary

class TestIndicators(unittest.TestCase):
    def setUp(self):
        np.random.seed(42)
        self.prices = np.random.rand(1000) * 100

    def legacy_alma(self, prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: int = 6) -> np.ndarray:
        """Original Loop-based Arnaud Legoux Moving Average for verification"""
        m = offset * (period - 1)
        s = period / sigma
        result = np.zeros_like(prices)
        weights = np.zeros(period)

        for i in range(period):
            weights[i] = np.exp(-((i - m) ** 2) / (2 * s * s))
        weights /= weights.sum()

        for i in range(period - 1, len(prices)):
            result[i] = np.dot(prices[i - period + 1:i + 1], weights)
        return result

    def test_alma_correctness(self):
        """Test that the optimized ALMA matches the legacy implementation"""
        periods = [9, 20, 50]
        offsets = [0.85, 0.5]
        sigmas = [6, 3]

        for p in periods:
            for o in offsets:
                for s in sigmas:
                    with self.subTest(period=p, offset=o, sigma=s):
                        expected = self.legacy_alma(self.prices, period=p, offset=o, sigma=s)
                        # We haven't applied the optimization yet, so this should pass (comparing identical code effectively)
                        # Once we optimize, it should still pass.
                        actual = IndicatorLibrary.alma(self.prices, period=p, offset=o, sigma=s)

                        np.testing.assert_allclose(actual, expected, atol=1e-10, err_msg=f"ALMA mismatch for p={p}, o={o}, s={s}")

if __name__ == '__main__':
    unittest.main()
