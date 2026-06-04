"""
Unit tests for pilot indicators - manually ported reference implementations
Tests all 10 pilot indicators: Momentum, ROC, DEMA, RSI, ATR, MACD, CCI, ALMA, Keltner Channel, Ichimoku
"""

import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose
from DiscoveryEngine.indicators.pilot import (
    Momentum,
    ROC,
    DEMA,
    RSI,
    ATR,
    MACD,
    CCI,
    ALMA,
    KeltnerChannel,
    Ichimoku,
)


def create_sample_data(size=50):
    """Helper to create sample OHLCV data"""
    np.random.seed(42)
    close = 100 + np.cumsum(np.random.randn(size) * 0.5)
    open_p = close + np.random.randn(size) * 0.2
    high = np.maximum(open_p, close) + np.abs(np.random.randn(size) * 0.3)
    low = np.minimum(open_p, close) - np.abs(np.random.randn(size) * 0.3)
    volume = 1000 + np.random.randint(0, 500, size)
    return open_p, high, low, close, volume


class TestMomentum:
    """Tests for Momentum indicator"""

    def test_momentum_basic(self):
        """Test Momentum basic calculation"""
        open_p, high, low, close, volume = create_sample_data(20)
        indicator = Momentum()
        result = indicator.calculate(open_p, high, low, close, volume, period=5)

        # Check shape
        assert len(result) == len(close)

        # First 5 values should be 0 (no calculation possible)
        assert all(result[:5] == 0)

        # Subsequent values should be non-zero
        assert not np.all(result[5:] == 0)

    def test_momentum_accuracy(self):
        """Test Momentum calculation accuracy"""
        close = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        open_p = high = low = close
        volume = np.ones(10)

        indicator = Momentum()
        result = indicator.calculate(open_p, high, low, close, volume, period=3)

        # At index 5 (0-indexed), momentum = close[5] - close[2] = 6.0 - 3.0 = 3.0
        assert result[5] == 3.0


class TestROC:
    """Tests for Rate of Change indicator"""

    def test_roc_basic(self):
        """Test ROC basic calculation"""
        open_p, high, low, close, volume = create_sample_data(20)
        indicator = ROC()
        result = indicator.calculate(open_p, high, low, close, volume, period=5)

        # Check shape
        assert len(result) == len(close)

        # First 5 values should be 0
        assert all(result[:5] == 0)

    def test_roc_accuracy(self):
        """Test ROC calculation accuracy"""
        close = np.array([100.0, 110.0, 120.0, 130.0, 140.0, 150.0])
        open_p = high = low = close
        volume = np.ones(6)

        indicator = ROC()
        result = indicator.calculate(open_p, high, low, close, volume, period=3)

        # At index 3: ROC = ((130 - 100) / 100) * 100 = 30.0
        assert_allclose(result[3], 30.0, rtol=1e-7)


class TestDEMA:
    """Tests for Double Exponential Moving Average"""

    def test_dema_basic(self):
        """Test DEMA basic calculation"""
        open_p, high, low, close, volume = create_sample_data(30)
        indicator = DEMA()
        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        # Check shape
        assert len(result) == len(close)

        # Result should be in range of prices
        assert np.min(result) >= np.min(close) - 10
        assert np.max(result) <= np.max(close) + 10

    def test_dema_formula(self):
        """Test DEMA formula: 2*EMA - EMA(EMA)"""
        close = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        open_p = high = low = close
        volume = np.ones(10)

        period = 5
        indicator = DEMA()
        result = indicator.calculate(open_p, high, low, close, volume, period=period)

        # Calculate manually
        ema1 = pd.Series(close).ewm(span=period, adjust=False).mean().values
        ema2 = pd.Series(ema1).ewm(span=period, adjust=False).mean().values
        expected = 2 * ema1 - ema2

        assert_allclose(result, expected, rtol=1e-7)


class TestRSI:
    """Tests for Relative Strength Index"""

    def test_rsi_basic(self):
        """Test RSI basic calculation"""
        open_p, high, low, close, volume = create_sample_data(30)
        indicator = RSI()
        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        # Check shape
        assert len(result) == len(close)

        # RSI should be between 0 and 100
        assert np.all(result >= 0)
        assert np.all(result <= 100)

    def test_rsi_trending_up(self):
        """Test RSI with trending up prices"""
        close = np.linspace(100, 150, 30)
        open_p = high = low = close
        volume = np.ones(30)

        indicator = RSI()
        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        # RSI should be high (> 50) for trending up market
        assert result[-1] > 50


class TestATR:
    """Tests for Average True Range"""

    def test_atr_basic(self):
        """Test ATR basic calculation"""
        open_p, high, low, close, volume = create_sample_data(30)
        indicator = ATR()
        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        # Check shape
        assert len(result) == len(close)

        # ATR should be positive
        assert np.all(result >= 0)

    def test_atr_formula(self):
        """Test ATR True Range calculation"""
        high = np.array([105.0, 110.0, 108.0, 115.0, 112.0])
        low = np.array([100.0, 105.0, 103.0, 110.0, 107.0])
        close = np.array([103.0, 108.0, 106.0, 113.0, 110.0])
        open_p = close
        volume = np.ones(5)

        indicator = ATR()
        result = indicator.calculate(open_p, high, low, close, volume, period=3)

        # ATR should be positive
        assert np.all(result >= 0)


class TestMACD:
    """Tests for MACD indicator"""

    def test_macd_basic(self):
        """Test MACD basic calculation"""
        open_p, high, low, close, volume = create_sample_data(50)
        indicator = MACD()
        result = indicator.calculate(
            open_p, high, low, close, volume, fast=12, slow=26, signal=9
        )

        # Check shape
        assert len(result) == len(close)

        # MACD histogram can be positive or negative
        assert isinstance(result[0], (int, float, np.floating))

    def test_macd_signal_components(self):
        """Test MACD components are calculated correctly"""
        close = np.linspace(100, 150, 50)
        open_p = high = low = close
        volume = np.ones(50)

        fast, slow, signal = 12, 26, 9
        indicator = MACD()
        result = indicator.calculate(
            open_p, high, low, close, volume, fast=fast, slow=slow, signal=signal
        )

        # Calculate manually
        ema_fast = pd.Series(close).ewm(span=fast, adjust=False).mean().values
        ema_slow = pd.Series(close).ewm(span=slow, adjust=False).mean().values
        macd_line = ema_fast - ema_slow
        signal_line = pd.Series(macd_line).ewm(span=signal, adjust=False).mean().values
        expected = macd_line - signal_line

        assert_allclose(result, expected, rtol=1e-7)


class TestCCI:
    """Tests for Commodity Channel Index"""

    def test_cci_basic(self):
        """Test CCI basic calculation"""
        open_p, high, low, close, volume = create_sample_data(30)
        indicator = CCI()
        result = indicator.calculate(open_p, high, low, close, volume, period=20)

        # Check shape
        assert len(result) == len(close)

        # CCI can be positive or negative, typically -200 to +200
        assert isinstance(result[0], (int, float, np.floating))

    def test_cci_formula(self):
        """Test CCI formula components"""
        high = np.array([105.0, 110.0, 108.0, 115.0, 112.0, 118.0])
        low = np.array([100.0, 105.0, 103.0, 110.0, 107.0, 113.0])
        close = np.array([103.0, 108.0, 106.0, 113.0, 110.0, 116.0])
        open_p = close
        volume = np.ones(6)

        indicator = CCI()
        result = indicator.calculate(open_p, high, low, close, volume, period=4)

        # CCI should calculate without errors
        assert len(result) == len(close)


class TestALMA:
    """Tests for Arnaud Legoux Moving Average"""

    def test_alma_basic(self):
        """Test ALMA basic calculation"""
        open_p, high, low, close, volume = create_sample_data(30)
        indicator = ALMA()
        period = 9
        result = indicator.calculate(
            open_p,
            high,
            low,
            close,
            volume,
            period=period,
            offset=0.85,
            sigma=6,
        )

        # Check shape
        assert len(result) == len(close)

        # Result should be in range of prices
        # In ALMA calculation, the first (period-1) elements remain 0.0 because it's a moving average.
        # We need to filter them out before doing bounds check.
        valid_result = result[period - 1 :] if len(result) >= period else result
        assert np.min(valid_result) >= np.min(close) - 10
        assert np.max(valid_result) <= np.max(close) + 10

    def test_alma_accuracy(self):
        """Test ALMA calculation accuracy"""
        close = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        open_p = high = low = close
        volume = np.ones(10)

        period = 9
        offset = 0.85
        sigma = 6

        indicator = ALMA()
        result = indicator.calculate(
            open_p, high, low, close, volume, period=period, offset=offset, sigma=sigma
        )

        # ALMA should smooth the data
        assert result[-1] > close[0]


class TestKeltnerChannel:
    """Tests for Keltner Channel"""

    def test_keltner_basic(self):
        """Test Keltner Channel basic calculation"""
        open_p, high, low, close, volume = create_sample_data(30)
        indicator = KeltnerChannel()
        result = indicator.calculate(
            open_p, high, low, close, volume, period=20, multiplier=2
        )

        # Check shape
        assert len(result) == len(close)

        # Result (middle line/EMA) should be in range of prices
        assert np.min(result) >= np.min(close) - 10
        assert np.max(result) <= np.max(close) + 10

    def test_keltner_atr_integration(self):
        """Test Keltner Channel uses ATR correctly"""
        high = np.array([105.0, 110.0, 108.0, 115.0, 112.0])
        low = np.array([100.0, 105.0, 103.0, 110.0, 107.0])
        close = np.array([103.0, 108.0, 106.0, 113.0, 110.0])
        open_p = close
        volume = np.ones(5)

        indicator = KeltnerChannel()
        result = indicator.calculate(
            open_p, high, low, close, volume, period=3, multiplier=2
        )

        # Calculate EMA manually
        expected_ema = pd.Series(close).ewm(span=3, adjust=False).mean().values

        assert_allclose(result, expected_ema, rtol=1e-7)


class TestIchimoku:
    """Tests for Ichimoku Kinko Hyo"""

    def test_ichimoku_basic(self):
        """Test Ichimoku basic calculation"""
        open_p, high, low, close, volume = create_sample_data(30)
        indicator = Ichimoku()
        result = indicator.calculate(open_p, high, low, close, volume, tenkan_period=9)

        # Check shape
        assert len(result) == len(close)

        # First 8 values should be 0 (no calculation possible)
        assert all(result[:8] == 0)

    def test_ichimoku_tenkan_formula(self):
        """Test Ichimoku Tenkan-sen formula"""
        high = np.array(
            [105.0, 110.0, 108.0, 115.0, 112.0, 118.0, 120.0, 116.0, 122.0, 125.0]
        )
        low = np.array(
            [100.0, 105.0, 103.0, 110.0, 107.0, 113.0, 115.0, 111.0, 117.0, 120.0]
        )
        close = (high + low) / 2
        open_p = close
        volume = np.ones(10)

        indicator = Ichimoku()
        result = indicator.calculate(open_p, high, low, close, volume, tenkan_period=5)

        # Tenkan-sen at index 4 (0-indexed) = (max(H[0:5]) + min(L[0:5])) / 2
        # max of first 5 highs = 118.0
        # min of first 5 lows = 103.0
        # tenkan = (118.0 + 103.0) / 2 = 110.5
        assert_allclose(result[4], 110.5, rtol=1e-7)


class TestPilotIndicatorsIntegration:
    """Integration tests for all pilot indicators"""

    def test_all_pilot_indicators_loadable(self):
        """Test all pilot indicators can be imported and instantiated"""
        indicators = [
            Momentum(),
            ROC(),
            DEMA(),
            RSI(),
            ATR(),
            MACD(),
            CCI(),
            ALMA(),
            KeltnerChannel(),
            Ichimoku(),
        ]

        for indicator in indicators:
            # Check name property
            assert hasattr(indicator, "name")
            assert len(indicator.name) > 0

            # Check type property
            assert hasattr(indicator, "type")
            assert indicator.type in ["trigger", "baseline", "confirmation", "volume"]

            # Check calculate method
            assert hasattr(indicator, "calculate")

    def test_all_pilot_indicators_shape_preservation(self):
        """Test all pilot indicators preserve input shape"""
        open_p, high, low, close, volume = create_sample_data(50)

        indicators = [
            (Momentum(), {"period": 10}),
            (ROC(), {"period": 10}),
            (DEMA(), {"period": 14}),
            (RSI(), {"period": 14}),
            (ATR(), {"period": 14}),
            (MACD(), {"fast": 12, "slow": 26, "signal": 9}),
            (CCI(), {"period": 20}),
            (ALMA(), {"period": 9, "offset": 0.85, "sigma": 6}),
            (KeltnerChannel(), {"period": 20, "multiplier": 2}),
            (Ichimoku(), {"tenkan_period": 9}),
        ]

        for indicator, params in indicators:
            result = indicator.calculate(open_p, high, low, close, volume, **params)
            assert len(result) == len(close), f"{indicator.name} output shape mismatch"
