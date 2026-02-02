"""
Unit tests for the DiscoveryEngine indicator compatibility layer.

This test file verifies that the new IndicatorLibrary in DiscoveryEngine/indicators/library.py
correctly wraps the modern class-based indicators and provides a drop-in replacement for the
legacy execution.indicators_library implementation.
"""

import numpy as np
import pandas as pd
import pytest
from DiscoveryEngine.indicators.library import IndicatorLibrary


class TestBaselineIndicators:
    """Test baseline/trend indicator compatibility wrappers."""

    def test_sma(self):
        """Test SMA wrapper produces valid output."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = IndicatorLibrary.sma(prices, period=4)

        # Check shape
        assert len(result) == len(prices)

        # Check NaNs at start
        assert np.isnan(result[0])
        assert np.isnan(result[2])
        assert not np.isnan(result[3])

        # Last value should be reasonable (average of last 4)
        assert 7.0 < result[-1] < 9.0

    def test_ema(self):
        """Test EMA wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0])
        result = IndicatorLibrary.ema(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # First value should be NaN
        assert np.isnan(result[0])

        # EMA should follow price trend
        assert not np.isnan(result[-1])
        assert result[-1] > 100

    def test_smma(self):
        """Test SMMA wrapper produces valid output."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = IndicatorLibrary.smma(prices, period=4)

        # Check shape
        assert len(result) == len(prices)

        # Should have values after warmup period
        assert not np.isnan(result[-1])

    def test_hull_ma(self):
        """Test Hull MA wrapper produces valid output."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = IndicatorLibrary.hull_ma(prices, period=4)

        # Check shape
        assert len(result) == len(prices)

        # Check NaNs at start
        assert np.isnan(result[0])
        assert np.isnan(result[3])
        assert not np.isnan(result[4])

        # Last value should be close to last price (HMA is fast)
        assert 9.0 < result[-1] < 11.0

    def test_alma(self):
        """Test ALMA wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
        result = IndicatorLibrary.alma(prices, period=5)

        # Check shape
        assert len(result) == len(prices)

        # Should have values after warmup
        assert not np.isnan(result[-1])
        assert result[-1] > 100

    def test_jma(self):
        """Test JMA wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0])
        result = IndicatorLibrary.jma(prices, period=4)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_tema(self):
        """Test TEMA wrapper produces valid output."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = IndicatorLibrary.tema(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_dema(self):
        """Test DEMA wrapper produces valid output."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = IndicatorLibrary.dema(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_kama(self):
        """Test KAMA wrapper produces valid output."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = IndicatorLibrary.kama(prices, period=5)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_zlema(self):
        """Test ZLEMA wrapper produces valid output."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = IndicatorLibrary.zlema(prices, period=4)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_t3(self):
        """Test T3 wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0])
        result = IndicatorLibrary.t3(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_vwma(self):
        """Test VWMA wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0])
        volume = np.array([100, 200, 300, 400, 500])
        result = IndicatorLibrary.vwma(prices, volume, period=3)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])


class TestMomentumIndicators:
    """Test momentum indicator compatibility wrappers."""

    def test_rsi(self):
        """Test RSI wrapper produces valid output."""
        prices = np.array([100, 102, 104, 106, 108, 106, 104, 102, 100, 98])
        result = IndicatorLibrary.rsi(prices, period=5)

        # Check shape
        assert len(result) == len(prices)

        # RSI should be between 0 and 100 (in valid region)
        valid_part = result[5:]
        assert np.all(valid_part >= 0)
        assert np.all(valid_part <= 100)

        # With the up-then-down pattern, final RSI should be mid-range
        assert 30 < result[-1] < 70

    def test_impulse_macd(self):
        """Test Impulse MACD wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
        result = IndicatorLibrary.impulse_macd(prices, fast=3, slow=6, signal=2)

        # Check shape
        assert len(result) == len(prices)

        # With increasing prices, histogram should be positive at the end
        assert result[-1] > 0

    def test_trix(self):
        """Test TRIX wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
        result = IndicatorLibrary.trix(prices, period=5)

        # Check shape
        assert len(result) == len(prices)

        # With increasing prices, TRIX should be positive
        assert result[-1] > 0

    def test_stochastic(self):
        """Test Stochastic wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111, 112, 113, 114])
        low = np.array([95, 96, 97, 98, 99, 100, 101, 102, 103, 104])
        close = np.array([100, 101, 102, 103, 104, 105, 106, 107, 108, 109])
        result = IndicatorLibrary.stochastic(high, low, close, k_period=5)

        # Check shape
        assert len(result) == len(close)

        # Stochastic should be between 0 and 100 (in valid region)
        assert result[-1] >= 0
        assert result[-1] <= 100

    def test_williams_r(self):
        """Test Williams %R wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111, 112, 113, 114])
        low = np.array([95, 96, 97, 98, 99, 100, 101, 102, 103, 104])
        close = np.array([100, 101, 102, 103, 104, 105, 106, 107, 108, 109])
        result = IndicatorLibrary.williams_r(high, low, close, period=5)

        # Check shape
        assert len(result) == len(close)

        # Williams %R should be between -100 and 0
        assert -100 <= result[-1] <= 0

    def test_cci(self):
        """Test CCI wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110])
        low = np.array([95, 96, 97, 98, 99, 100])
        close = np.array([100, 101, 102, 103, 104, 105])
        result = IndicatorLibrary.cci(high, low, close, period=3)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_mfi(self):
        """Test MFI wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111, 112, 113, 114])
        low = np.array([95, 96, 97, 98, 99, 100, 101, 102, 103, 104])
        close = np.array([100, 101, 102, 103, 104, 105, 106, 107, 108, 109])
        volume = np.array([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000])
        result = IndicatorLibrary.mfi(high, low, close, volume, period=5)

        # Check shape
        assert len(result) == len(close)

        # MFI should be between 0 and 100 (in valid region)
        assert 0 <= result[-1] <= 100

    def test_roc(self):
        """Test ROC wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0])
        result = IndicatorLibrary.roc(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # With increasing prices, ROC should be positive
        assert result[-1] > 0

    def test_momentum(self):
        """Test Momentum wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0])
        result = IndicatorLibrary.momentum(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # With increasing prices, momentum should be positive
        assert result[-1] > 0

    def test_qqe(self):
        """Test QQE wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0])
        result = IndicatorLibrary.qqe(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_ppo(self):
        """Test PPO wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0])
        result = IndicatorLibrary.ppo(prices, fast=3, slow=6)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_ultimate_oscillator(self):
        """Test Ultimate Oscillator wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110])
        low = np.array([95, 96, 97, 98, 99, 100])
        close = np.array([100, 101, 102, 103, 104, 105])
        result = IndicatorLibrary.ultimate_oscillator(high, low, close)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_fisher_transform(self):
        """Test Fisher Transform wrapper produces valid output."""
        high = np.array([10., 11., 12., 13., 14., 15., 14., 13., 12., 11., 10.])
        low = high - 1.0
        result = IndicatorLibrary.fisher_transform(high, low, period=3)

        # Check shape
        assert len(result) == len(high)

        # Check first few are NaN (rolling window)
        assert np.isnan(result[0])
        assert np.isnan(result[1])

        # Check subsequent values are NOT NaN
        valid_part = result[2:]
        assert not np.isnan(valid_part).any(), "Fisher Transform produced NaNs in valid region"


class TestVolatilityIndicators:
    """Test volatility indicator compatibility wrappers."""

    def test_atr(self):
        """Test ATR wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111, 112, 113, 114])
        low = np.array([95, 96, 97, 98, 99, 100, 101, 102, 103, 104])
        close = np.array([100, 101, 102, 103, 104, 105, 106, 107, 108, 109])
        result = IndicatorLibrary.atr(high, low, close, period=3)

        # Check shape
        assert len(result) == len(close)

        # ATR should be positive
        assert result[-1] > 0

    def test_keltner_width(self):
        """Test Keltner Width wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110])
        low = np.array([95, 96, 97, 98, 99, 100])
        close = np.array([100, 101, 102, 103, 104, 105])
        result = IndicatorLibrary.keltner_width(high, low, close, period=3)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_donchian_width(self):
        """Test Donchian Width wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110])
        low = np.array([95, 96, 97, 98, 99, 100])
        result = IndicatorLibrary.donchian_width(high, low, period=3)

        # Check shape
        assert len(result) == len(high)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_bb_width(self):
        """Test Bollinger Bands Width wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0])
        result = IndicatorLibrary.bb_width(prices, period=4)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_chaikin_volatility(self):
        """Test Chaikin Volatility wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111])
        low = np.array([95, 96, 97, 98, 99, 100, 101])
        result = IndicatorLibrary.chaikin_volatility(high, low, period=3)

        # Check shape
        assert len(result) == len(high)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_mass_index(self):
        """Test Mass Index wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111, 112])
        low = np.array([95, 96, 97, 98, 99, 100, 101, 102])
        result = IndicatorLibrary.mass_index(high, low, period=5)

        # Check shape
        assert len(result) == len(high)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_schaff_trend(self):
        """Test Schaff Trend wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0])
        result = IndicatorLibrary.schaff_trend(prices, fast=5, slow=10, cycle=5)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_schaff_trend_cycle(self):
        """Test Schaff Trend Cycle wrapper produces valid output."""
        close = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0])
        result = IndicatorLibrary.schaff_trend_cycle(close, period=5)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_ulcer_index(self):
        """Test Ulcer Index wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0])
        result = IndicatorLibrary.ulcer_index(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_historical_volatility(self):
        """Test Historical Volatility wrapper produces valid output."""
        prices = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0])
        result = IndicatorLibrary.historical_volatility(prices, period=3)

        # Check shape
        assert len(result) == len(prices)

        # Should produce valid values
        assert not np.isnan(result[-1])


class TestVolumeIndicators:
    """Test volume indicator compatibility wrappers."""

    def test_obv(self):
        """Test OBV wrapper produces valid output."""
        close = np.array([100, 101, 102, 103, 104])
        volume = np.array([100, 200, 300, 400, 500])
        result = IndicatorLibrary.obv(close, volume)

        # Check shape
        assert len(result) == len(close)

        # OBV should accumulate
        assert result[-1] != 0

    def test_cmf(self):
        """Test CMF wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110])
        low = np.array([95, 96, 97, 98, 99, 100])
        close = np.array([100, 101, 102, 103, 104, 105])
        volume = np.array([100, 200, 300, 400, 500, 600])
        result = IndicatorLibrary.cmf(high, low, close, volume, period=3)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_volume_oscillator(self):
        """Test Volume Oscillator wrapper produces valid output."""
        volume = np.array([100, 200, 300, 400, 500, 600, 700])
        result = IndicatorLibrary.volume_oscillator(volume, fast=3, slow=6)

        # Check shape
        assert len(result) == len(volume)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_vortex(self):
        """Test Vortex wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111])
        low = np.array([95, 96, 97, 98, 99, 100, 101])
        close = np.array([100, 101, 102, 103, 104, 105, 106])
        result = IndicatorLibrary.vortex(high, low, close, period=3)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_klinger_oscillator(self):
        """Test Klinger Oscillator wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110])
        low = np.array([95, 96, 97, 98, 99, 100])
        close = np.array([100, 101, 102, 103, 104, 105])
        volume = np.array([100, 200, 300, 400, 500, 600])
        result = IndicatorLibrary.klinger_oscillator(high, low, close, volume)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_wae(self):
        """Test WAE (Waddah Attar Explosion) wrapper produces valid output."""
        high = np.array([105, 106, 107, 108, 109, 110, 111, 112])
        low = np.array([95, 96, 97, 98, 99, 100, 101, 102])
        close = np.array([100, 101, 102, 103, 104, 105, 106, 107])
        result = IndicatorLibrary.wae(high, low, close, sensitivity=100, fast=3, slow=5)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])

    def test_waddah_attar_explosion(self):
        """Test Waddah Attar Explosion (simplified) wrapper produces valid output."""
        close = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0])
        result = IndicatorLibrary.waddah_attar_explosion(close, sensitivity=100)

        # Check shape
        assert len(result) == len(close)

        # Should produce valid values
        assert not np.isnan(result[-1])


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_array(self):
        """Test handling of empty arrays."""
        prices = np.array([])
        result = IndicatorLibrary.sma(prices, period=5)

        # Should return empty array
        assert len(result) == 0

    def test_single_value(self):
        """Test handling of single value arrays."""
        prices = np.array([100.0])
        result = IndicatorLibrary.sma(prices, period=5)

        # Should return array with NaN
        assert len(result) == 1
        assert np.isnan(result[0])

    def test_constant_prices(self):
        """Test handling of constant prices."""
        prices = np.full(50, 100.0)
        result = IndicatorLibrary.rsi(prices, period=14)

        # RSI of constant prices should be around 50
        assert np.abs(result[-1] - 50.0) < 10

    def test_nan_handling(self):
        """Test handling of NaN values in input."""
        prices = np.array([100.0, 101.0, np.nan, 103.0, 104.0, 105.0])
        result = IndicatorLibrary.sma(prices, period=3)

        # Should return array of same length
        assert len(result) == len(prices)

        # NaN propagation depends on indicator implementation
        # Just verify it doesn't crash
        assert result is not None

    def test_large_period(self):
        """Test handling when period exceeds data length."""
        prices = np.array([1.0, 2.0, 3.0])
        result = IndicatorLibrary.sma(prices, period=10)

        # Should return array with NaNs
        assert len(result) == len(prices)
        assert np.isnan(result[-1])

    def test_minimum_period(self):
        """Test with minimum valid period."""
        prices = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        result = IndicatorLibrary.sma(prices, period=2)

        # Should work with period=2
        assert len(result) == len(prices)
        assert not np.isnan(result[-1])
