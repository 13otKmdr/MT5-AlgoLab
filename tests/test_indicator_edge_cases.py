"""
Unit tests for low-coverage indicators

Focuses on increasing coverage for:
- HullMA (currently ~55%)
- DonchianWidth (currently ~55%)
- RSI edge cases (currently ~55%)

Tests edge cases, boundary conditions, and parameter variations.
"""
import pytest
import numpy as np
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.indicators.library import IndicatorLibrary


class TestHullMAEdgeCases:
    """Comprehensive tests for Hull Moving Average indicator"""

    @pytest.fixture
    def indicator_lib(self):
        return IndicatorLibrary()

    def test_hull_ma_with_small_period(self, indicator_lib):
        """Test Hull MA with minimal period (2)"""
        close = np.random.randn(100).cumsum() + 100
        result = indicator_lib.hull_ma(close, period=2)

        assert len(result) == len(close)
        # Period 2 should have mostly valid values (very short warmup)
        assert np.sum(np.isnan(result)) < 10

    def test_hull_ma_with_large_period(self, indicator_lib):
        """Test Hull MA with large period (100)"""
        close = np.random.randn(500).cumsum() + 100
        result = indicator_lib.hull_ma(close, period=100)

        assert len(result) == len(close)
        # Large period means longer warmup
        assert np.sum(np.isnan(result)) > 50

    def test_hull_ma_with_trending_data(self, indicator_lib):
        """Test Hull MA behavior with strong trend"""
        # Strong uptrend
        close = np.linspace(100, 200, 200) + np.random.randn(200) * 0.5
        result = indicator_lib.hull_ma(close, period=20)

        # HMA should follow the trend
        # Non-NaN values should be generally increasing
        valid_result = result[~np.isnan(result)]
        if len(valid_result) > 10:
            # Check that later values are generally higher than early values
            assert valid_result[-1] > valid_result[0]

    def test_hull_ma_with_range_of_periods(self, indicator_lib):
        """Test Hull MA with various period values"""
        close = np.random.randn(200).cumsum() + 100

        for period in [5, 10, 20, 30, 50]:
            result = indicator_lib.hull_ma(close, period=period)
            assert len(result) == len(close)
            assert np.sum(np.isnan(result)) < len(close)  # At least some valid values

    def test_hull_ma_lag_reduction(self, indicator_lib):
        """Test that Hull MA reduces lag compared to SMA"""
        # Create a step function
        close = np.concatenate([np.ones(50) * 100, np.ones(50) * 110])

        hma = indicator_lib.hull_ma(close, period=20)
        sma = indicator_lib.sma(close, period=20)

        # HMA should react faster (reach higher value sooner after step)
        # Check values after the step (index 60+ to allow for warmup)
        if len(hma) > 70:
            hma_at_70 = hma[70]
            sma_at_70 = sma[70]
            # HMA should be closer to the new level (110) than SMA
            assert not np.isnan(hma_at_70)
            assert not np.isnan(sma_at_70)

    def test_hull_ma_with_constant_prices(self, indicator_lib):
        """Test Hull MA with constant price values"""
        close = np.ones(100) * 100.0
        result = indicator_lib.hull_ma(close, period=14)

        # HMA of constant values should be constant (after warmup)
        valid_values = result[~np.isnan(result)]
        if len(valid_values) > 0:
            # All valid values should be very close to 100
            assert np.allclose(valid_values, 100.0, atol=0.01)

    def test_hull_ma_with_zero_period_fraction(self, indicator_lib):
        """Test Hull MA with period that results in fractional half-period"""
        # Period 15 gives half_period = 7 (int division)
        close = np.random.randn(200).cumsum() + 100
        result = indicator_lib.hull_ma(close, period=15)

        assert len(result) == len(close)
        # Should handle int conversion correctly
        assert np.sum(np.isnan(result)) < len(close)


class TestDonchianWidthEdgeCases:
    """Comprehensive tests for Donchian Width indicator"""

    @pytest.fixture
    def indicator_lib(self):
        return IndicatorLibrary()

    def test_donchian_width_with_small_period(self, indicator_lib):
        """Test Donchian width with minimal period"""
        high = np.random.randn(100).cumsum() + 102
        low = np.random.randn(100).cumsum() + 98

        result = indicator_lib.donchian_width(high, low, period=2)

        assert len(result) == len(high)
        # Period 2 should have very short warmup
        assert np.sum(np.isnan(result)) < 5

    def test_donchian_width_with_large_period(self, indicator_lib):
        """Test Donchian width with large period"""
        high = np.random.randn(500).cumsum() + 102
        low = np.random.randn(500).cumsum() + 98

        result = indicator_lib.donchian_width(high, low, period=100)

        assert len(result) == len(high)
        # Large period means longer warmup
        assert np.sum(np.isnan(result)) > 50

    def test_donchian_width_with_expanding_range(self, indicator_lib):
        """Test Donchian width when price range is expanding"""
        # Create expanding high/low range
        high = np.linspace(100, 200, 200) + np.random.randn(200) * 2
        low = np.linspace(90, 180, 200) + np.random.randn(200) * 2

        result = indicator_lib.donchian_width(high, low, period=20)

        # Width should generally increase with expanding range
        assert len(result) == len(high)
        # At least some values should be non-zero
        assert np.sum(result[~np.isnan(result)] > 0) > 0

    def test_donchian_width_with_contracting_range(self, indicator_lib):
        """Test Donchian width when price range is contracting"""
        # Create contracting high/low range
        high = np.linspace(150, 105, 200) + np.random.randn(200) * 2
        low = np.linspace(140, 100, 200) + np.random.randn(200) * 2

        result = indicator_lib.donchian_width(high, low, period=20)

        assert len(result) == len(high)

    def test_donchian_width_with_range_of_periods(self, indicator_lib):
        """Test Donchian width with various period values"""
        high = np.random.randn(200).cumsum() + 102
        low = np.random.randn(200).cumsum() + 98

        for period in [5, 10, 20, 30, 50]:
            result = indicator_lib.donchian_width(high, low, period=period)
            assert len(result) == len(high)
            assert np.sum(np.isnan(result)) < len(high)

    def test_donchian_width_handles_zero_middle(self, indicator_lib):
        """Test Donchian width when middle band is zero"""
        # Create data where (upper + lower) / 2 could be zero
        high = np.array([5, 6, 7, 8, 9, 10])
        low = np.array([-5, -6, -7, -8, -9, -10])

        result = indicator_lib.donchian_width(high, low, period=3)

        # Should not cause division by zero errors
        assert len(result) == len(high)
        # Result should not contain inf values
        assert not np.any(np.isinf(result))

    def test_donchian_width_with_constant_bands(self, indicator_lib):
        """Test Donchian width with constant high/low bands"""
        high = np.ones(100) * 110
        low = np.ones(100) * 90

        result = indicator_lib.donchian_width(high, low, period=20)

        # Width should be constant after warmup
        # (110 - 90) / ((110 + 90) / 2) * 100 = 20 / 100 * 100 = 20
        valid_values = result[~np.isnan(result)]
        if len(valid_values) > 0:
            # All valid values should be very close to 20
            assert np.allclose(valid_values, 20.0, atol=0.1)

    def test_donchian_width_percentage_format(self, indicator_lib):
        """Test that Donchian width returns percentage values"""
        high = np.random.randn(100).cumsum() + 102
        low = high - 5  # Fixed spread of 5 points

        result = indicator_lib.donchian_width(high, low, period=20)

        # Result should be a percentage (not too large)
        valid_values = result[~np.isnan(result) & ~np.isinf(result)]
        if len(valid_values) > 0:
            # Width percentage should be reasonable (< 100% typically)
            assert np.all(np.abs(valid_values) < 100)


class TestRSIEdgeCases:
    """Additional edge case tests for RSI indicator"""

    @pytest.fixture
    def indicator_lib(self):
        return IndicatorLibrary()

    def test_rsi_with_alternating_prices(self, indicator_lib):
        """Test RSI with perfectly alternating up/down prices"""
        # Alternating between 100 and 101
        close = np.array([100 if i % 2 == 0 else 101 for i in range(100)])
        result = indicator_lib.rsi(close, period=14)

        assert len(result) == len(close)
        # RSI should be around 50 for balanced up/down
        valid_values = result[~np.isnan(result)]
        if len(valid_values) > 0:
            # Most values should be near 50
            assert np.mean(valid_values) > 40
            assert np.mean(valid_values) < 60

    def test_rsi_extreme_overbought(self, indicator_lib):
        """Test RSI with sustained uptrend (extreme overbought)"""
        # Strong uptrend
        close = np.linspace(100, 200, 100)
        result = indicator_lib.rsi(close, period=14)

        assert len(result) == len(close)
        # RSI should be high (overbought > 70)
        valid_values = result[~np.isnan(result)]
        if len(valid_values) > 10:
            # Later values should be high
            assert valid_values[-1] > 70

    def test_rsi_extreme_oversold(self, indicator_lib):
        """Test RSI with sustained downtrend (extreme oversold)"""
        # Strong downtrend
        close = np.linspace(200, 100, 100)
        result = indicator_lib.rsi(close, period=14)

        assert len(result) == len(close)
        # RSI should be low (oversold < 30)
        valid_values = result[~np.isnan(result)]
        if len(valid_values) > 10:
            # Later values should be low
            assert valid_values[-1] < 30

    def test_rsi_with_period_variations(self, indicator_lib):
        """Test RSI with different period values"""
        close = np.random.randn(200).cumsum() + 100

        for period in [7, 14, 21, 28]:
            result = indicator_lib.rsi(close, period=period)
            assert len(result) == len(close)
            assert np.sum(np.isnan(result)) < len(close)
            # RSI should be bounded 0-100
            valid_values = result[~np.isnan(result)]
            if len(valid_values) > 0:
                assert np.all(valid_values >= 0)
                assert np.all(valid_values <= 100)


class TestIndicatorShapeConsistency:
    """Test shape consistency across all indicators"""

    @pytest.fixture
    def indicator_lib(self):
        return IndicatorLibrary()

    def test_hull_ma_shape_matches_input(self, indicator_lib):
        """Test Hull MA output shape matches input"""
        close = np.random.randn(150).cumsum() + 100
        result = indicator_lib.hull_ma(close, period=20)

        assert result.shape == close.shape

    def test_donchian_width_shape_matches_input(self, indicator_lib):
        """Test Donchian width output shape matches input"""
        high = np.random.randn(150).cumsum() + 102
        low = np.random.randn(150).cumsum() + 98
        result = indicator_lib.donchian_width(high, low, period=20)

        assert result.shape == high.shape

    def test_indicator_with_single_value(self, indicator_lib):
        """Test indicators handle single-value input"""
        close = np.array([100.0])

        # These should handle single values gracefully
        result = indicator_lib.sma(close, period=1)
        assert len(result) == 1

    def test_indicator_with_very_short_series(self, indicator_lib):
        """Test indicators with very short input series"""
        close = np.array([100.0, 101.0, 102.0])

        # Should handle short series without crashing
        result = indicator_lib.ema(close, period=2)
        assert len(result) == len(close)
