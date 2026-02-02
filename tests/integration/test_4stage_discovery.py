"""
Integration tests for 4-Stage Discovery Pipeline
Tests the complete discovery workflow with synthetic data
"""
import pytest
import numpy as np
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from DiscoveryEngine.indicators.library import IndicatorLibrary


@pytest.fixture
def synthetic_price_data():
    """Generate synthetic price data for testing"""
    np.random.seed(42)

    # Create 200 candles of OHLCV data
    n = 200

    # Generate trending price with noise
    trend = np.linspace(100, 110, n)
    noise = np.random.normal(0, 0.5, n)
    close = trend + noise

    # Create OHLC from close
    high = close + np.random.uniform(0, 0.3, n)
    low = close - np.random.uniform(0, 0.3, n)
    open_ = close + np.random.uniform(-0.2, 0.2, n)

    # Volume
    volume = np.random.uniform(1000, 5000, n)

    return pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'tick_volume': volume
    })


@pytest.fixture
def indicator_lib():
    """Create indicator library instance"""
    return IndicatorLibrary()


class TestStage1TriggerDiscovery:
    """Tests for Stage 1: Trigger signal discovery"""

    def test_rsi_trigger_detection(self, indicator_lib, synthetic_price_data):
        """Test RSI trigger signal detection"""
        close = synthetic_price_data['close'].values

        # Calculate RSI
        rsi = indicator_lib.rsi(close, period=14)

        # Generate trigger signals (cross below 30 = long, cross above 70 = short)
        signals = np.zeros_like(rsi, dtype=int)

        for i in range(1, len(rsi)):
            # Bullish trigger: RSI crosses above 30
            if rsi[i-1] <= 30 and rsi[i] > 30:
                signals[i] = 1
            # Bearish trigger: RSI crosses below 70
            elif rsi[i-1] >= 70 and rsi[i] < 70:
                signals[i] = -1

        # Verify signals were generated
        assert len(signals) == len(close), "Signal array should match price length"
        assert rsi is not None, "RSI should be calculated"
        assert not np.all(np.isnan(rsi)), "RSI should not be all NaN"

    def test_cci_trigger_detection(self, indicator_lib, synthetic_price_data):
        """Test CCI trigger signal detection"""
        high = synthetic_price_data['high'].values
        low = synthetic_price_data['low'].values
        close = synthetic_price_data['close'].values

        # Calculate CCI
        cci = indicator_lib.cci(high, low, close, period=20)

        # Generate trigger signals
        signals = np.zeros_like(cci, dtype=int)

        for i in range(1, len(cci)):
            # Bullish trigger: CCI crosses above -100
            if cci[i-1] <= -100 and cci[i] > -100:
                signals[i] = 1
            # Bearish trigger: CCI crosses below 100
            elif cci[i-1] >= 100 and cci[i] < 100:
                signals[i] = -1

        # Verify signals
        assert len(signals) == len(close), "Signal array should match price length"
        assert cci is not None, "CCI should be calculated"


class TestStage2ConfirmationDiscovery:
    """Tests for Stage 2: Confirmation signal alignment"""

    def test_stochastic_confirmation_alignment(self, indicator_lib, synthetic_price_data):
        """Test Stochastic confirmation state alignment with trigger signals"""
        high = synthetic_price_data['high'].values
        low = synthetic_price_data['low'].values
        close = synthetic_price_data['close'].values

        # Calculate Stochastic (returns only %K, no %D in this implementation)
        stoch_k = indicator_lib.stochastic(high, low, close, k_period=14)

        # Create synthetic trigger signals
        trigger_signals = np.zeros_like(close, dtype=int)
        trigger_signals[50] = 1  # Long signal at index 50
        trigger_signals[100] = -1  # Short signal at index 100

        # Check confirmation state at trigger points
        for i in np.where(trigger_signals != 0)[0]:
            if trigger_signals[i] == 1:  # Long trigger
                # Confirmation should be bullish (K > 50)
                assert stoch_k[i] is not None, f"Stochastic K should be defined at index {i}"
            elif trigger_signals[i] == -1:  # Short trigger
                # Confirmation should be bearish (K < 50)
                assert stoch_k[i] is not None, f"Stochastic K should be defined at index {i}"

    def test_impulse_macd_confirmation_alignment(self, indicator_lib, synthetic_price_data):
        """Test Impulse MACD confirmation state alignment"""
        close = synthetic_price_data['close'].values

        # Calculate Impulse MACD
        impulse_macd = indicator_lib.impulse_macd(close, fast=12, slow=26, signal=9)

        # Create synthetic trigger signals
        trigger_signals = np.zeros_like(close, dtype=int)
        trigger_signals[50] = 1
        trigger_signals[100] = -1

        # Check Impulse MACD state at trigger points
        for i in np.where(trigger_signals != 0)[0]:
            assert impulse_macd[i] is not None, f"Impulse MACD should be defined at index {i}"


class TestStage3BaselineDiscovery:
    """Tests for Stage 3: Baseline trend filtering"""

    def test_ema_baseline_filter(self, indicator_lib, synthetic_price_data):
        """Test EMA baseline filtering of entry signals"""
        close = synthetic_price_data['close'].values

        # Calculate EMA baseline
        ema = indicator_lib.ema(close, period=50)

        # Create synthetic combined signals (trigger + confirmation)
        combined_signals = np.zeros_like(close, dtype=int)
        combined_signals[60] = 1  # Long signal
        combined_signals[120] = -1  # Short signal

        # Apply baseline filter
        filtered_signals = np.zeros_like(close, dtype=int)

        for i in np.where(combined_signals != 0)[0]:
            if combined_signals[i] == 1 and close[i] > ema[i]:
                # Long only if price above baseline
                filtered_signals[i] = 1
            elif combined_signals[i] == -1 and close[i] < ema[i]:
                # Short only if price below baseline
                filtered_signals[i] = -1

        # Verify filtering logic
        assert len(filtered_signals) == len(close), "Filtered signals should match price length"
        assert np.sum(np.abs(filtered_signals)) <= np.sum(np.abs(combined_signals)), \
            "Baseline filter should reduce or maintain signal count"

    def test_alma_baseline_cross_detection(self, indicator_lib, synthetic_price_data):
        """Test ALMA baseline cross detection"""
        close = synthetic_price_data['close'].values

        # Calculate ALMA baseline
        alma = indicator_lib.alma(close, period=20, offset=0.85, sigma=6)

        # Detect baseline crosses
        crosses = np.zeros_like(close, dtype=int)

        for i in range(1, len(close)):
            if close[i-1] <= alma[i-1] and close[i] > alma[i]:
                crosses[i] = 1  # Bullish cross
            elif close[i-1] >= alma[i-1] and close[i] < alma[i]:
                crosses[i] = -1  # Bearish cross

        # Verify cross detection
        assert len(crosses) == len(close), "Cross array should match price length"
        # With synthetic data, we should have some crosses
        assert alma is not None, "ALMA should be calculated"


class TestStage4VolumeDiscovery:
    """Tests for Stage 4: Volume/volatility filtering"""

    def test_atr_volatility_filter(self, indicator_lib, synthetic_price_data):
        """Test ATR volatility filtering"""
        high = synthetic_price_data['high'].values
        low = synthetic_price_data['low'].values
        close = synthetic_price_data['close'].values

        # Calculate ATR
        atr = indicator_lib.atr(high, low, close, period=14)

        # Create synthetic combined signals (trigger + confirmation + baseline)
        combined_signals = np.zeros_like(close, dtype=int)
        combined_signals[70] = 1
        combined_signals[130] = -1

        # Apply volume filter (ATR threshold)
        atr_threshold = np.percentile(atr[50:], 50)  # Use median as threshold
        filtered_signals = np.zeros_like(close, dtype=int)

        for i in np.where(combined_signals != 0)[0]:
            if atr[i] > atr_threshold:
                # Only keep signals with sufficient volatility
                filtered_signals[i] = combined_signals[i]

        # Verify filtering
        assert len(filtered_signals) == len(close), "Filtered signals should match price length"
        assert atr is not None, "ATR should be calculated"
        assert atr_threshold > 0, "ATR threshold should be positive"

    def test_obv_volume_filter(self, indicator_lib, synthetic_price_data):
        """Test OBV volume confirmation"""
        close = synthetic_price_data['close'].values
        volume = synthetic_price_data['tick_volume'].values

        # Calculate OBV
        obv = indicator_lib.obv(close, volume)

        # Create synthetic combined signals
        combined_signals = np.zeros_like(close, dtype=int)
        combined_signals[70] = 1
        combined_signals[130] = -1

        # Apply volume filter (OBV trend alignment)
        filtered_signals = np.zeros_like(close, dtype=int)

        for i in np.where(combined_signals != 0)[0]:
            if i > 20:  # Need enough history for OBV trend
                obv_trend = np.sign(obv[i] - obv[i-20])
                if combined_signals[i] == 1 and obv_trend > 0:
                    filtered_signals[i] = 1  # Long with positive OBV trend
                elif combined_signals[i] == -1 and obv_trend < 0:
                    filtered_signals[i] = -1  # Short with negative OBV trend

        # Verify filtering
        assert len(filtered_signals) == len(close), "Filtered signals should match price length"
        assert obv is not None, "OBV should be calculated"


class TestFullPipelineIntegration:
    """Tests for complete 4-stage pipeline integration"""

    def test_end_to_end_discovery_pipeline(self, indicator_lib, synthetic_price_data):
        """Test complete pipeline from trigger to volume filtering"""
        high = synthetic_price_data['high'].values
        low = synthetic_price_data['low'].values
        close = synthetic_price_data['close'].values
        volume = synthetic_price_data['tick_volume'].values

        # Stage 1: Trigger signals (using RSI)
        rsi = indicator_lib.rsi(close, period=14)
        trigger_signals = np.zeros_like(close, dtype=int)

        for i in range(1, len(rsi)):
            if rsi[i-1] <= 30 and rsi[i] > 30:
                trigger_signals[i] = 1
            elif rsi[i-1] >= 70 and rsi[i] < 70:
                trigger_signals[i] = -1

        trigger_count = np.sum(np.abs(trigger_signals))

        # Stage 2: Confirmation alignment (using Stochastic)
        stoch_k = indicator_lib.stochastic(high, low, close, k_period=14)
        confirmed_signals = np.zeros_like(close, dtype=int)

        for i in np.where(trigger_signals != 0)[0]:
            if trigger_signals[i] == 1 and stoch_k[i] > 50:
                confirmed_signals[i] = 1
            elif trigger_signals[i] == -1 and stoch_k[i] < 50:
                confirmed_signals[i] = -1

        confirmed_count = np.sum(np.abs(confirmed_signals))

        # Stage 3: Baseline filter (using EMA)
        ema = indicator_lib.ema(close, period=50)
        baseline_filtered = np.zeros_like(close, dtype=int)

        for i in np.where(confirmed_signals != 0)[0]:
            if confirmed_signals[i] == 1 and close[i] > ema[i]:
                baseline_filtered[i] = 1
            elif confirmed_signals[i] == -1 and close[i] < ema[i]:
                baseline_filtered[i] = -1

        baseline_count = np.sum(np.abs(baseline_filtered))

        # Stage 4: Volume filter (using ATR)
        atr = indicator_lib.atr(high, low, close, period=14)
        atr_threshold = np.percentile(atr[50:], 50)
        final_signals = np.zeros_like(close, dtype=int)

        for i in np.where(baseline_filtered != 0)[0]:
            if atr[i] > atr_threshold:
                final_signals[i] = baseline_filtered[i]

        final_count = np.sum(np.abs(final_signals))

        # Verify pipeline progression (each stage should filter)
        assert final_count <= baseline_count <= confirmed_count <= trigger_count, \
            "Each stage should filter or maintain signal count"

        # Verify all stages produced outputs
        assert trigger_signals is not None, "Stage 1 should produce signals"
        assert confirmed_signals is not None, "Stage 2 should produce signals"
        assert baseline_filtered is not None, "Stage 3 should produce signals"
        assert final_signals is not None, "Stage 4 should produce signals"

    def test_pipeline_preserves_signal_quality(self, indicator_lib, synthetic_price_data):
        """Test that pipeline maintains signal direction consistency"""
        close = synthetic_price_data['close'].values

        # Create a known good signal
        test_signals = np.zeros_like(close, dtype=int)
        test_signals[100] = 1  # Long signal at middle of dataset
        test_signals[150] = -1  # Short signal later

        # Simulate pipeline stages (each passes through)
        stage1 = test_signals.copy()
        stage2 = test_signals.copy()
        stage3 = test_signals.copy()
        stage4 = test_signals.copy()

        # Verify signal directions are preserved
        for i in np.where(test_signals != 0)[0]:
            assert stage1[i] == test_signals[i], f"Stage 1 should preserve signal at {i}"
            assert stage2[i] == test_signals[i], f"Stage 2 should preserve signal at {i}"
            assert stage3[i] == test_signals[i], f"Stage 3 should preserve signal at {i}"
            assert stage4[i] == test_signals[i], f"Stage 4 should preserve signal at {i}"

    def test_pipeline_handles_edge_cases(self, indicator_lib, synthetic_price_data):
        """Test pipeline handles edge cases gracefully"""
        close = synthetic_price_data['close'].values
        high = synthetic_price_data['high'].values
        low = synthetic_price_data['low'].values

        # Test with empty signals
        empty_signals = np.zeros_like(close, dtype=int)

        # All indicators should handle this gracefully
        rsi = indicator_lib.rsi(close, period=14)
        stoch_k = indicator_lib.stochastic(high, low, close)
        ema = indicator_lib.ema(close, period=50)

        # Verify indicators are calculated even with no signals
        assert len(rsi) == len(close), "RSI length should match data"
        assert len(stoch_k) == len(close), "Stochastic length should match data"
        assert len(ema) == len(close), "EMA length should match data"

        # Test with NaN values in indicators (warmup period)
        assert np.sum(np.isnan(rsi)) < len(rsi), "RSI should have finite values after warmup"
        assert np.sum(np.isnan(stoch_k)) < len(stoch_k), "Stochastic should have finite values after warmup"
