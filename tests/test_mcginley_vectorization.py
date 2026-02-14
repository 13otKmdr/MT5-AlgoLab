
import pytest
import numpy as np
import pandas as pd
from DiscoveryEngine.indicators.baseline.mcginley_dynamic import McGinleyDynamic

class TestMcGinleyVectorization:
    """
    Tests to verify that the vectorized implementation of McGinley Dynamic
    matches the original iterative logic exactly.
    """

    @pytest.fixture
    def sample_data(self):
        np.random.seed(42)
        return np.random.lognormal(mean=4.6, sigma=0.02, size=100)

    def test_ema_method_vectorization(self, sample_data):
        close = sample_data
        period = 12
        constant = 5.0
        indicator = McGinleyDynamic()

        # Vectorized calculation
        result_actual = indicator.calculate(None, None, None, close, None, period=period, ma_method='ema')

        # Original iterative logic reconstruction
        ma = pd.Series(close).ewm(span=period, adjust=False).mean().values
        expected = np.zeros_like(close)
        expected[0] = np.nan

        for i in range(1, len(close)):
            ma_prev = ma[i - 1]
            price = close[i]
            ratio = price / ma_prev
            denominator = constant * period * (ratio ** 4) + 1e-10
            expected[i] = ma_prev + (price - ma_prev) / denominator

        np.testing.assert_allclose(result_actual, expected, rtol=1e-10, err_msg="EMA method vectorization mismatch")

    def test_smma_method_vectorization(self, sample_data):
        close = sample_data
        period = 12
        constant = 5.0
        indicator = McGinleyDynamic()

        # Vectorized calculation
        result_actual = indicator.calculate(None, None, None, close, None, period=period, ma_method='smma')

        # Original iterative logic reconstruction for SMMA
        ma_smma = np.zeros_like(close)
        if len(close) >= period:
            ma_smma[period-1] = np.mean(close[:period])
            for i in range(period, len(close)):
                ma_smma[i] = (ma_smma[i-1] * (period - 1) + close[i]) / period

        expected = np.zeros_like(close)
        expected[0] = np.nan
        for i in range(1, len(close)):
            ma_prev = ma_smma[i - 1]
            if ma_prev == 0:
                expected[i] = np.nan
                continue
            price = close[i]
            ratio = price / ma_prev
            denominator = constant * period * (ratio ** 4) + 1e-10
            expected[i] = ma_prev + (price - ma_prev) / denominator

        np.testing.assert_allclose(result_actual, expected, rtol=1e-10, equal_nan=True, err_msg="SMMA method vectorization mismatch")

    def test_lwma_method_vectorization(self, sample_data):
        close = sample_data
        period = 12
        constant = 5.0
        indicator = McGinleyDynamic()

        # Vectorized calculation
        result_actual = indicator.calculate(None, None, None, close, None, period=period, ma_method='lwma')

        # Original iterative logic reconstruction for LWMA
        ma_lwma = np.zeros_like(close)
        weights = np.arange(1, period + 1)
        for i in range(period - 1, len(close)):
            ma_lwma[i] = np.dot(close[i - period + 1:i + 1], weights) / weights.sum()

        expected = np.zeros_like(close)
        expected[0] = np.nan
        for i in range(1, len(close)):
            ma_prev = ma_lwma[i - 1]
            if ma_prev == 0:
                expected[i] = np.nan
                continue
            price = close[i]
            ratio = price / ma_prev
            denominator = constant * period * (ratio ** 4) + 1e-10
            expected[i] = ma_prev + (price - ma_prev) / denominator

        np.testing.assert_allclose(result_actual, expected, rtol=1e-10, equal_nan=True, err_msg="LWMA method vectorization mismatch")
