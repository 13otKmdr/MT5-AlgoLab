"""
Tests for momentum indicators (Wave 2)
Test coverage for basic functionality, shape validation, and error handling.
"""
import pytest
import numpy as np
from numpy.testing import assert_allclose

from DiscoveryEngine.indicators.momentum import (
    AnchoredMomentum,
    Fibonacci_Channel,
    Price_Momentum_Oscillator,
    Squeeze_Momentum_Indicator,
    Polychromatic_momentum___extended,
    RecursiveMA,
    Schaff_trend_cycle___nlma,
    Schaff_trend_Jurik_volty_adaptive_RSX,
    TTF,
    Trendilo,
    TrendLord,
    Twiggs_Money_Flow,
    Volatility_quality,
    Vortex,
    ZeroLagEMA,
    Zero_lag_MA,
)


class TestAnchoredMomentum:
    """Tests for AnchoredMomentum indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = AnchoredMomentum()
        assert ind.name == 'ANCHOREDMOMENTUM'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = AnchoredMomentum()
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
        ind = AnchoredMomentum()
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
        ind = AnchoredMomentum()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestFibonacciChannel:
    """Tests for Fibonacci_Channel indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Fibonacci_Channel()
        assert ind.name == 'FIBONACCI_CHANNEL'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Fibonacci_Channel()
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
        ind = Fibonacci_Channel()
        open_p = np.random.randn(20) * 10 + 100
        high = open_p + 1
        low = open_p - 1
        close = open_p
        volume = np.ones(20) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == open_p.shape

    def test_empty_input(self):
        """Test with empty input arrays"""
        ind = Fibonacci_Channel()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)
        ind = Fibonacci_Channel()
        open_p = np.random.randn(20) * 10 + 100
        high = open_p + 1
        low = open_p - 1
        close = open_p
        volume = np.ones(20) * 1000

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == open_p.shape


class TestPriceMomentumOscillator:
    """Tests for Price_Momentum_Oscillator indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Price_Momentum_Oscillator()
        assert ind.name == 'PRICE_MOMENTUM_OSCILLATOR'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Price_Momentum_Oscillator()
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
        ind = Price_Momentum_Oscillator()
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
        ind = Price_Momentum_Oscillator()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestSqueezeMomentumIndicator:
    """Tests for Squeeze_Momentum_Indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Squeeze_Momentum_Indicator()
        assert ind.name == 'SQUEEZE_MOMENTUM_INDICATOR'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Squeeze_Momentum_Indicator()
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
        ind = Squeeze_Momentum_Indicator()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTTF:
    """Tests for TTF indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = TTF()
        assert ind.name == 'TTF'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = TTF()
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
        ind = TTF()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTrendilo:
    """Tests for Trendilo indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Trendilo()
        assert ind.name == 'TRENDILO'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Trendilo()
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
        ind = Trendilo()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTrendLord:
    """Tests for TrendLord indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = TrendLord()
        assert ind.name == 'TRENDLORD'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = TrendLord()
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
        ind = TrendLord()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestTwiggsMoneyFlow:
    """Tests for Twiggs_Money_Flow indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Twiggs_Money_Flow()
        assert ind.name == 'TWIGGS_MONEY_FLOW'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Twiggs_Money_Flow()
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
        ind = Twiggs_Money_Flow()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestVolatilityQuality:
    """Tests for Volatility_quality indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Volatility_quality()
        assert ind.name == 'VOLATILITY_QUALITY'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Volatility_quality()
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
        ind = Volatility_quality()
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
    """Tests for RecursiveMA indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = RecursiveMA()
        assert ind.name == 'RECURSIVEMA'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = RecursiveMA()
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
        ind = RecursiveMA()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestSchaffTrendCycleNlma:
    """Tests for Schaff_trend_cycle___nlma indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Schaff_trend_cycle___nlma()
        assert ind.name == 'SCHAFF_TREND_CYCLE___NLMA'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Schaff_trend_cycle___nlma()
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
        ind = Schaff_trend_cycle___nlma()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestSchaffTrendJurikVoltyAdaptiveRSX:
    """Tests for Schaff_trend_Jurik_volty_adaptive_RSX indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Schaff_trend_Jurik_volty_adaptive_RSX()
        assert ind.name == 'SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Schaff_trend_Jurik_volty_adaptive_RSX()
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
        ind = Schaff_trend_Jurik_volty_adaptive_RSX()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)


class TestPolychromaticMomentumExtended:
    """Tests for Polychromatic_momentum___extended indicator"""

    def test_initialization(self):
        """Test indicator can be initialized"""
        ind = Polychromatic_momentum___extended()
        assert ind.name == 'POLYCHROMATIC_MOMENTUM___EXTENDED'
        assert ind.type == 'trigger'

    def test_calculate_basic(self):
        """Test basic calculation with sample data"""
        ind = Polychromatic_momentum___extended()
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
        ind = Polychromatic_momentum___extended()
        open_p = np.array([])
        high = np.array([])
        low = np.array([])
        close = np.array([])
        volume = np.array([])

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == (0,)
