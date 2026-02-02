"""
Tests for momentum indicators (Wave 2)
Test coverage for basic functionality, shape validation, and error handling.
"""
import pytest
import numpy as np
from numpy.testing import assert_allclose

from DiscoveryEngine.indicators.momentum import (
    ANCHOREDMOMENTUM,
    FIBONACCI_DAILY_CHANNELS,
    PRICE_MOMENTUM_OSCILLATOR,
    SQUEEZE_MOMENTUM_INDICATOR,
    POLYCHROMATIC_MOMENTUM___EXTENDED,
    RECURSIVE_MA,
    SCHAFF_TREND_CYCLE_NLMA,
    SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX,
    TREND_TRIGGER_FACTOR,
    TRENDILO,
    TRENDLORD,
    TWIGGS_MONEY_FLOW,
    VOLATILITY_QUALITY,
    VORTEX,
    ZERO_LAG_EMA,
    ZERO_LAG_MA,
)


class TestAnchoredMomentum:
    """Tests for ANCHOREDMOMENTUM indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = ANCHOREDMOMENTUM()
        assert ind.name == 'ANCHOREDMOMENTUM'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = ANCHOREDMOMENTUM()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(10) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_calculate_with_custom_params(self):
        """Test calculation with custom parameters"""
        ind = ANCHOREDMOMENTUM()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume,
                               AMOM_LB_l=10, AMOM_LB_sl=12)
        assert result is not None

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = ANCHOREDMOMENTUM()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestFibonacciChannel:
    """Tests for FIBONACCI_DAILY_CHANNELS indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = FIBONACCI_DAILY_CHANNELS()
        assert ind.name == 'FIBONACCI_CHANNEL'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = FIBONACCI_DAILY_CHANNELS()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_shape_preservation(self):
        """Test output shape matches input shape"""
        ind = FIBONACCI_DAILY_CHANNELS()
        open_p = np.random.randn(20) * 10 + 100
        high = open_p + 1
        low = open_p - 1
        close = open_p
        volume = np.ones(20) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == open_p.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = FIBONACCI_DAILY_CHANNELS()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)
        ind = FIBONACCI_DAILY_CHANNELS()
        open_p = np.random.randn(20) * 10 + 100
        high = open_p + 1
        low = open_p - 1
        close = open_p
        volume = np.ones(20) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == open_p.shape


class TestPriceMomentumOscillator:
    """Tests for PRICE_MOMENTUM_OSCILLATOR indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = PRICE_MOMENTUM_OSCILLATOR()
        assert ind.name == 'PRICE_MOMENTUM_OSCILLATOR'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = PRICE_MOMENTUM_OSCILLATOR()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_with_trending_data(self):
        """Test with trending price data"""
        ind = PRICE_MOMENTUM_OSCILLATOR()
        # Trending up
        open_p = np.linspace(100, 120, 30)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(30) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = PRICE_MOMENTUM_OSCILLATOR()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestSqueezeMomentumIndicator:
    """Tests for SQUEEZE_MOMENTUM_INDICATOR"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = SQUEEZE_MOMENTUM_INDICATOR()
        assert ind.name == 'SQUEEZE_MOMENTUM_INDICATOR'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = SQUEEZE_MOMENTUM_INDICATOR()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = SQUEEZE_MOMENTUM_INDICATOR()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTTF:
    """Tests for TREND_TRIGGER_FACTOR indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = TREND_TRIGGER_FACTOR()
        assert ind.name == 'TREND_TRIGGER_FACTOR'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = TREND_TRIGGER_FACTOR()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = TREND_TRIGGER_FACTOR()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTrendilo:
    """Tests for TRENDILO indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = TRENDILO()
        assert ind.name == 'TRENDILO'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = TRENDILO()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = TRENDILO()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTrendLord:
    """Tests for TRENDLORD indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = TRENDLORD()
        assert ind.name == 'TRENDLORD'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = TRENDLORD()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = TRENDLORD()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTwiggsMoneyFlow:
    """Tests for TWIGGS_MONEY_FLOW indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = TWIGGS_MONEY_FLOW()
        assert ind.name == 'TWIGGS_MONEY_FLOW'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = TWIGGS_MONEY_FLOW()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = TWIGGS_MONEY_FLOW()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestVolatilityQuality:
    """Tests for VOLATILITY_QUALITY indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = VOLATILITY_QUALITY()
        assert ind.name == 'VOLATILITY_QUALITY'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = VOLATILITY_QUALITY()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = VOLATILITY_QUALITY()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestVortex:
    """Tests for Vortex indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Vortex()
        assert ind.name == 'VORTEX'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Vortex()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = Vortex()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestZeroLagEMA:
    """Tests for ZeroLagEMA indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = ZeroLagEMA()
        assert ind.name == 'ZEROLAGEMA'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = ZeroLagEMA()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = ZeroLagEMA()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestZeroLagMA:
    """Tests for Zero_lag_MA indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Zero_lag_MA()
        assert ind.name == 'ZERO_LAG_MA'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Zero_lag_MA()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = Zero_lag_MA()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestRecursiveMA:
    """Tests for RECURSIVE_MA indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = RECURSIVE_MA()
        assert ind.name == 'RECURSIVEMA'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = RECURSIVE_MA()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = RECURSIVE_MA()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestSchaffTrendCycleNlma:
    """Tests for SCHAFF_TREND_CYCLE_NLMA indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = SCHAFF_TREND_CYCLE_NLMA()
        assert ind.name == 'SCHAFF_TREND_CYCLE___NLMA'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = SCHAFF_TREND_CYCLE_NLMA()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = SCHAFF_TREND_CYCLE_NLMA()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestSchaffTrendJurikVoltyAdaptiveRSX:
    """Tests for SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX()
        assert ind.name == 'SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestPolychromaticMomentumExtended:
    """Tests for POLYCHROMATIC_MOMENTUM___EXTENDED indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = POLYCHROMATIC_MOMENTUM___EXTENDED()
        assert ind.name == 'POLYCHROMATIC_MOMENTUM___EXTENDED'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = POLYCHROMATIC_MOMENTUM___EXTENDED()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(5) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result is not None
        assert result.shape == close.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = POLYCHROMATIC_MOMENTUM___EXTENDED()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)
