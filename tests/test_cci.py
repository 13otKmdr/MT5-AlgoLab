import numpy as np
import pytest
import sys
import os

# Ensure DiscoveryEngine is importable
sys.path.append(os.getcwd())

from DiscoveryEngine.indicators.trigger.cci import CCI

class TestCCI:
    def test_cci_calculation_correctness(self):
        """
        Test CCI calculation against manually verified values.
        """
        # Setup
        # TP = [10, 10, 40]
        # Period = 3
        # SMA = 20
        # MD = 40/3
        # CCI = 100

        high = np.array([10, 10, 40])
        low = np.array([10, 10, 40])
        close = np.array([10, 10, 40])
        open_p = np.zeros(3)
        volume = np.zeros(3)

        indicator = CCI()
        result = indicator.calculate(open_p, high, low, close, volume, period=3)

        # Expected result
        # Index 0, 1: 0 (not enough data)
        # Index 2: 100

        assert result[0] == 0
        assert result[1] == 0
        assert np.isclose(result[2], 100.0)

    def test_cci_constant_values(self):
        """
        Test CCI with constant values. MD should be 0.
        CCI should handle division by zero (return 0).
        """
        N = 100
        val = 50.0
        high = np.full(N, val)
        low = np.full(N, val)
        close = np.full(N, val)
        open_p = np.full(N, val)
        volume = np.zeros(N)

        indicator = CCI()
        result = indicator.calculate(open_p, high, low, close, volume, period=20)

        # MD will be 0. Div by zero should be handled.
        # Original code: if mean_dev != 0 check implies 0 if mean_dev is 0.
        # My code uses np.divide with where=mean_dev!=0, initializing result with 0.

        assert np.all(result == 0.0)

    def test_cci_input_shapes(self):
        """
        Test with larger random input to ensure shapes are handled correctly.
        """
        N = 1000
        high = np.random.rand(N)
        low = np.random.rand(N)
        close = np.random.rand(N)
        open_p = np.random.rand(N)
        volume = np.random.rand(N)

        indicator = CCI()
        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        assert len(result) == N
        assert np.all(result[:13] == 0) # First period-1 should be 0
