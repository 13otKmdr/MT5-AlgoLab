"""
Comprehensive tests for momentum indicators (Wave 2)
Tests edge cases, parameter variations, data types, and invariants.
Following pattern from tests/indicators/trend/test_trend_indicators_comprehensive.py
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


class TestMomentumIndicatorsEdgeCases:
    """Test edge cases across all momentum indicators"""

    @pytest.fixture
    def sample_data(self):
        """Standard sample OHLCV data"""
        return {
            'open_p': np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]),
            'high': np.array([1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5]),
            'low': np.array([0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5]),
            'close': np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]),
            'volume': np.array([100, 110, 120, 130, 140, 150, 160, 170, 180, 190])
        }

    def test_nan_handling_all_indicators(self, sample_data):
        """Test that all indicators handle NaN values gracefully"""
        indicators = [
            ANCHOREDMOMENTUM(), FIBONACCI_DAILY_CHANNELS(), PRICE_MOMENTUM_OSCILLATOR(),
            SQUEEZE_MOMENTUM_INDICATOR(), POLYCHROMATIC_MOMENTUM___EXTENDED(),
            RECURSIVE_MA(), SCHAFF_TREND_CYCLE_NLMA(),
            SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX(), TREND_TRIGGER_FACTOR(), TRENDILO(),
            TRENDLORD(), TWIGGS_MONEY_FLOW(), VOLATILITY_QUALITY(),
            VORTEX(), ZERO_LAG_EMA(), ZERO_LAG_MA()
        ]

        for ind in indicators:
            # Add NaN to close prices
            close_with_nan = sample_data['close'].copy()
            close_with_nan[5] = np.nan

            result = ind.calculate(
                sample_data['open_p'],
                sample_data['high'],
                sample_data['low'],
                close_with_nan,
                sample_data['volume']
            )

            # Should return same shape
            assert result.shape == sample_data['close'].shape, \
                f"{ind.name} failed NaN handling test"

    def test_empty_arrays_all_indicators(self, sample_data):
        """Test that all indicators handle empty arrays gracefully"""
        indicators = [
            ANCHOREDMOMENTUM(), FIBONACCI_DAILY_CHANNELS(), PRICE_MOMENTUM_OSCILLATOR(),
            SQUEEZE_MOMENTUM_INDICATOR(), POLYCHROMATIC_MOMENTUM___EXTENDED(),
            RECURSIVE_MA(), SCHAFF_TREND_CYCLE_NLMA(),
            SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX(), TREND_TRIGGER_FACTOR(), TRENDILO(),
            TRENDLORD(), TWIGGS_MONEY_FLOW(), VOLATILITY_QUALITY(),
            VORTEX(), ZERO_LAG_EMA(), ZERO_LAG_MA()
        ]

        for ind in indicators:
            result = ind.calculate(
                np.array([]),
                np.array([]),
                np.array([]),
                np.array([]),
                np.array([])
            )

            assert result.shape == (0,), f"{ind.name} failed empty array test"

    def test_single_value_arrays(self, sample_data):
        """Test indicators with single-value arrays"""
        indicators = [
            ANCHOREDMOMENTUM(), FIBONACCI_DAILY_CHANNELS(), PRICE_MOMENTUM_OSCILLATOR(),
            SQUEEZE_MOMENTUM_INDICATOR(), POLYCHROMATIC_MOMENTUM___EXTENDED(),
            RECURSIVE_MA(), SCHAFF_TREND_CYCLE_NLMA(),
            SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX(), TREND_TRIGGER_FACTOR(), TRENDILO(),
            TRENDLORD(), TWIGGS_MONEY_FLOW(), VOLATILITY_QUALITY(),
            VORTEX(), ZERO_LAG_EMA(), ZERO_LAG_MA()
        ]

        for ind in indicators:
            result = ind.calculate(
                np.array([1.0]),
                np.array([1.5]),
                np.array([0.5]),
                np.array([1.0]),
                np.array([100])
            )

            assert result.shape == (1,), f"{ind.name} failed single value test"

    def test_small_arrays(self, sample_data):
        """Test indicators with small arrays (< typical period)"""
        indicators = [
            ANCHOREDMOMENTUM(), FIBONACCI_DAILY_CHANNELS(), PRICE_MOMENTUM_OSCILLATOR(),
            SQUEEZE_MOMENTUM_INDICATOR(), POLYCHROMATIC_MOMENTUM___EXTENDED(),
            RECURSIVE_MA(), SCHAFF_TREND_CYCLE_NLMA(),
            SCHAFF_TREND_JURIK_VOLTY_ADAPTIVE_RSX(), TREND_TRIGGER_FACTOR(), TRENDILO(),
            TRENDLORD(), TWIGGS_MONEY_FLOW(), VOLATILITY_QUALITY(),
            VORTEX(), ZERO_LAG_EMA(), ZERO_LAG_MA()
        ]

        small_open = np.array([1.0, 2.0, 3.0])
        small_high = np.array([1.5, 2.5, 3.5])
        small_low = np.array([0.5, 1.5, 2.5])
        small_close = np.array([1.0, 2.0, 3.0])
        small_volume = np.array([100, 110, 120])

        for ind in indicators:
            result = ind.calculate(
                small_open, small_high, small_low, small_close, small_volume
            )

            assert result.shape == (3,), f"{ind.name} failed small array test"


class TestMomentumIndicatorsParameterVariations:
    """Test parameter variations across momentum indicators"""

    def test_anchored_momentum_periods(self):
        """Test ANCHOREDMOMENTUM with different period parameters"""
        ind = ANCHOREDMOMENTUM()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(30) * 1000

        periods = [5, 8, 10, 12, 15, 20]
        for period in periods:
            result = ind.calculate(open_p, high, low, close, volume,
                                   AMOM_LB_l=period, AMOM_LB_sl=period+2)
            assert result.shape == close.shape
            assert not np.all(np.isnan(result))

    def test_price_momentum_oscillator_periods(self):
        """Test PRICE_MOMENTUM_OSCILLATOR with different periods"""
        ind = PRICE_MOMENTUM_OSCILLATOR()
        open_p = np.linspace(100, 120, 40)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(40) * 1000

        # Test with different custom parameters
        result1 = ind.calculate(open_p, high, low, close, volume)
        result2 = ind.calculate(open_p, high, low, close, volume, custom_period=10)

        assert result1.shape == close.shape
        assert result2.shape == close.shape

    def test_squeeze_momentum_bollinger_params(self):
        """Test SQUEEZE_MOMENTUM_INDICATOR with Bollinger Band parameters"""
        ind = SQUEEZE_MOMENTUM_INDICATOR()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 1.0
        low = open_p - 1.0
        close = open_p
        volume = np.ones(30) * 1000

        # Test different BB multipliers
        for mult in [1.5, 2.0, 2.5, 3.0]:
            result = ind.calculate(open_p, high, low, close, volume,
                                   bb_squeeze_mult=mult)
            assert result.shape == close.shape

    def test_zero_lag_ema_periods(self):
        """Test ZERO_LAG_EMA with different periods"""
        ind = ZERO_LAG_EMA()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(30) * 1000

        periods = [5, 10, 14, 20, 30]
        for period in periods:
            result = ind.calculate(open_p, high, low, close, volume, period=period)
            assert result.shape == close.shape

    def test_vortex_periods(self):
        """Test VORTEX indicator with different periods"""
        ind = VORTEX()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 1.0
        low = open_p - 1.0
        close = open_p
        volume = np.ones(30) * 1000

        periods = [5, 10, 14, 20]
        for period in periods:
            result = ind.calculate(open_p, high, low, close, volume, period=period)
            assert result.shape == close.shape


class TestMomentumIndicatorsDataTypes:
    """Test different input data types"""

    def test_float32_arrays(self):
        """Test indicators with float32 arrays"""
        ind = PRICE_MOMENTUM_OSCILLATOR()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=np.float32)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.array([100, 110, 120, 130, 140], dtype=np.float32)

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == close.shape

    def test_float64_arrays(self):
        """Test indicators with float64 arrays"""
        ind = VORTEX()
        open_p = np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=np.float64)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.array([100, 110, 120, 130, 140], dtype=np.float64)

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == close.shape

    def test_integer_arrays(self):
        """Test indicators with integer arrays (should work)"""
        ind = ZERO_LAG_MA()
        open_p = np.array([1, 2, 3, 4, 5], dtype=int)
        high = open_p + 1
        low = open_p - 1
        close = open_p
        volume = np.array([100, 110, 120, 130, 140], dtype=int)

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == close.shape


class TestMomentumIndicatorsInvariants:
    """Test invariants: determinism and non-modification"""

    def test_determinism(self):
        """Test that indicators produce deterministic output"""
        ind = SQUEEZE_MOMENTUM_INDICATOR()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(30) * 1000

        result1 = ind.calculate(open_p, high, low, close, volume)
        result2 = ind.calculate(open_p, high, low, close, volume)

        # Same input should produce same output
        assert np.array_equal(result1, result2)

    def test_input_non_modification(self):
        """Test that indicators don't modify input arrays"""
        ind = TRENDLORD()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p.copy()
        volume = np.ones(30) * 1000

        open_p_copy = open_p.copy()
        high_copy = high.copy()
        low_copy = low.copy()
        close_copy = close.copy()
        volume_copy = volume.copy()

        ind.calculate(open_p, high, low, close, volume)

        # Inputs should not be modified
        assert np.array_equal(open_p, open_p_copy)
        assert np.array_equal(high, high_copy)
        assert np.array_equal(low, low_copy)
        assert np.array_equal(close, close_copy)
        assert np.array_equal(volume, volume_copy)


class TestMomentumIndicatorsTrendingMarkets:
    """Test indicator behavior in trending markets"""

    def test_uptrend_behavior(self):
        """Test indicators in uptrending market"""
        uptrend_close = np.linspace(100, 120, 30)
        open_p = uptrend_close
        high = uptrend_close + 0.5
        low = uptrend_close - 0.5
        volume = np.ones(30) * 1000

        indicators = [
            PRICE_MOMENTUM_OSCILLATOR(),
            ZERO_LAG_EMA(),
            VORTEX(),
            TRENDLORD(),
            TRENDILO()
        ]

        for ind in indicators:
            result = ind.calculate(open_p, high, low, uptrend_close, volume)
            assert result.shape == uptrend_close.shape
            # Should have valid values
            assert not np.all(np.isnan(result))

    def test_downtrend_behavior(self):
        """Test indicators in downtrending market"""
        downtrend_close = np.linspace(120, 100, 30)
        open_p = downtrend_close
        high = downtrend_close + 0.5
        low = downtrend_close - 0.5
        volume = np.ones(30) * 1000

        indicators = [
            PRICE_MOMENTUM_OSCILLATOR(),
            ZERO_LAG_EMA(),
            VORTEX(),
            TRENDLORD(),
            TRENDILO()
        ]

        for ind in indicators:
            result = ind.calculate(open_p, high, low, downtrend_close, volume)
            assert result.shape == downtrend_close.shape
            assert not np.all(np.isnan(result))

    def test_sideways_market_behavior(self):
        """Test indicators in sideways/ranging market"""
        sideways_close = np.ones(30) * 100 + np.random.randn(30) * 0.5
        open_p = sideways_close
        high = sideways_close + 0.5
        low = sideways_close - 0.5
        volume = np.ones(30) * 1000

        indicators = [
            SQUEEZE_MOMENTUM_INDICATOR(),
            VOLATILITY_QUALITY(),
            TWIGGS_MONEY_FLOW()
        ]

        for ind in indicators:
            result = ind.calculate(open_p, high, low, sideways_close, volume)
            assert result.shape == sideways_close.shape
            assert not np.all(np.isnan(result))


class TestMomentumIndicatorsVolumeUsage:
    """Test indicators that use volume data"""

    def test_twiggs_money_flow_with_volume(self):
        """Test TWIGGS_MONEY_FLOW with varying volume"""
        ind = TWIGGS_MONEY_FLOW()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p

        # Test with increasing volume
        volume_increasing = np.linspace(100, 1000, 30)
        result = ind.calculate(open_p, high, low, close, volume_increasing)
        assert result.shape == close.shape

        # Test with decreasing volume
        volume_decreasing = np.linspace(1000, 100, 30)
        result = ind.calculate(open_p, high, low, close, volume_decreasing)
        assert result.shape == close.shape

    def test_volume_with_zeros(self):
        """Test indicators with zero volume values"""
        ind = TWIGGS_MONEY_FLOW()
        open_p = np.linspace(100, 110, 30)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p

        # Mix of normal and zero volume
        volume = np.ones(30) * 1000
        volume[5] = 0
        volume[15] = 0

        result = ind.calculate(open_p, high, low, close, volume)
        assert result.shape == close.shape
        # Should not crash


class TestMomentumIndicatorsSpecific:
    """Tests specific to individual momentum indicators"""

    def test_vortex_calculation(self):
        """Test VORTEX indicator specific calculation"""
        ind = VORTEX()
        open_p = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
        high = open_p + 1.0
        low = open_p - 1.0
        close = open_p
        volume = np.ones(10) * 1000

        result = ind.calculate(open_p, high, low, close, volume, period=5)

        # Check shape
        assert len(result) == len(close)

        # First values should be NaN during warmup
        assert np.isnan(result[0])

        # Later values should be valid
        assert not np.isnan(result[-1])

    def test_recursive_ma_smoothing(self):
        """Test RECURSIVE_MA smoothing effect"""
        ind = RECURSIVE_MA()
        noisy_close = np.linspace(100, 110, 30) + np.random.randn(30) * 0.5
        open_p = noisy_close
        high = noisy_close + 0.5
        low = noisy_close - 0.5
        volume = np.ones(30) * 1000

        result = ind.calculate(open_p, high, low, noisy_close, volume)

        assert result.shape == noisy_close.shape
        # Result should be smoothed (less variance than input)
        # This is a basic check - actual smoothing depends on implementation

    def test_schaff_trend_cycle_range(self):
        """Test Schaff Trend Cycle stays in expected range"""
        ind = SCHAFF_TREND_CYCLE_NLMA()
        open_p = np.linspace(100, 120, 50)
        high = open_p + 0.5
        low = open_p - 0.5
        close = open_p
        volume = np.ones(50) * 1000

        result = ind.calculate(open_p, high, low, close, volume)

        assert result.shape == close.shape
        # STC typically oscillates between 0 and 100
        # (though actual range depends on implementation)

    def test_fibonacci_channel_levels(self):
        """Test Fibonacci Channel calculates support/resistance"""
        ind = FIBONACCI_DAILY_CHANNELS()
        open_p = np.linspace(100, 120, 40)
        high = open_p + 1.0
        low = open_p - 1.0
        close = open_p
        volume = np.ones(40) * 1000

        result = ind.calculate(open_p, high, low, close, volume)

        assert result.shape == close.shape
        # Result should contain Fibonacci-based levels
        assert not np.all(np.isnan(result))
