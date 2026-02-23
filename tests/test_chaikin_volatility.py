
import numpy as np
import pytest
from DiscoveryEngine.indicators.volume.chaikin_volatility import ChaikinVolatility

class TestChaikinVolatility:
    def test_chaikin_volatility_calculation(self):
        """Test Chaikin Volatility calculation correctness."""
        indicator = ChaikinVolatility()

        # Create synthetic data
        # High-Low range increasing -> Volatility increasing
        high = np.linspace(10, 20, 100)
        low = high - np.linspace(1, 5, 100) # Range increases from 1 to 5
        close = (high + low) / 2
        open_p = close
        volume = np.ones(100)

        period = 10
        result = indicator.calculate(open_p, high, low, close, volume, period=period)

        assert len(result) == len(high)
        # First 'period' values should be 0 or NaN depending on implementation details,
        # but in the original loop implementation they were 0.
        # The vectorized implementation should also yield 0.
        assert np.all(result[:period] == 0)

        # Volatility is increasing, so result should be positive eventually
        assert result[-1] > 0

    def test_flat_volatility(self):
        """Test with constant range (zero volatility change)."""
        indicator = ChaikinVolatility()
        high = np.linspace(10, 20, 50)
        low = high - 2.0 # Constant range of 2.0
        close = (high + low) / 2
        open_p = close
        volume = np.ones(50)

        result = indicator.calculate(open_p, high, low, close, volume, period=10)

        # EMA of constant range is constant.
        # (EMA - EMA_prev) / EMA_prev should be 0.
        assert np.allclose(result[10:], 0, atol=1e-10)

    def test_zero_range(self):
        """Test with zero range (High == Low)."""
        indicator = ChaikinVolatility()
        high = np.ones(50) * 10
        low = np.ones(50) * 10
        close = high
        open_p = high
        volume = np.ones(50)

        result = indicator.calculate(open_p, high, low, close, volume, period=10)

        # EMA will be 0.
        # Division by zero should be handled and return 0.
        assert np.all(result == 0)

    def test_short_data(self):
        """Test with data shorter than period."""
        indicator = ChaikinVolatility()
        high = np.array([10, 11, 12])
        low = high - 1
        close = (high + low) / 2
        open_p = close
        volume = np.ones(3)

        result = indicator.calculate(open_p, high, low, close, volume, period=10)

        assert len(result) == 3
        assert np.all(result == 0)
