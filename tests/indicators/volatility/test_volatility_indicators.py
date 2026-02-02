"""
Test suite for volatility indicators.

Tests basic functionality and shape validation for all volatility indicators.
"""

import pytest
import numpy as np
from numpy.testing import assert_allclose

from DiscoveryEngine.indicators.volatility.atr import ATR
from DiscoveryEngine.indicators.volatility.atr_kijun import ATRKijunSen
from DiscoveryEngine.indicators.volatility.keltner_channel import KeltnerChannel
from DiscoveryEngine.indicators.volatility.donchian_channel import DonchianChannel
from DiscoveryEngine.indicators.volatility.bollinger_bands import BollingerBands


@pytest.fixture
def sample_data():
    """Generate sample OHLCV data for testing."""
    np.random.seed(42)
    n = 100

    open_p = np.linspace(100, 110, n) + np.random.randn(n) * 0.5
    high = open_p + np.abs(np.random.randn(n)) * 1.0
    low = open_p - np.abs(np.random.randn(n)) * 1.0
    close = open_p + np.random.randn(n) * 0.5
    volume = np.random.randint(1000, 10000, n)

    return open_p, high, low, close, volume


class TestATR:
    """Test ATR indicator."""

    def test_initialization(self, sample_data):
        """Test ATR initialization."""
        open_p, high, low, close, volume = sample_data
        indicator = ATR()

        assert indicator.name == "ATR"
        assert indicator.type == "volatility"

    def test_calculate_shape(self, sample_data):
        """Test ATR returns correct shape."""
        open_p, high, low, close, volume = sample_data
        indicator = ATR()
        result = indicator.calculate(open_p, high, low, close, volume)

        assert result.shape == close.shape

    def test_calculate_with_default_period(self, sample_data):
        """Test ATR with default period."""
        open_p, high, low, close, volume = sample_data
        indicator = ATR()
        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        # Check that non-NaN values exist
        assert np.sum(~np.isnan(result)) > 0

        # Check that first 'period' values are NaN
        assert np.isnan(result[:13]).all()

    def test_calculate_with_custom_period(self, sample_data):
        """Test ATR with custom period."""
        open_p, high, low, close, volume = sample_data
        indicator = ATR()
        result = indicator.calculate(open_p, high, low, close, volume, period=20)

        assert result.shape == close.shape

    def test_atr_positive_values(self, sample_data):
        """Test that ATR returns positive values."""
        open_p, high, low, close, volume = sample_data
        indicator = ATR()
        result = indicator.calculate(open_p, high, low, close, volume, period=14)

        # Check that non-NaN values are positive
        valid_values = result[~np.isnan(result)]
        assert np.all(valid_values >= 0)


class TestATRKijunSen:
    """Test ATR Kijun-Sen indicator."""

    def test_initialization(self, sample_data):
        """Test ATRKijunSen initialization."""
        indicator = ATRKijunSen()

        assert indicator.name == "ATRKijunSen"
        assert indicator.type == "volatility"

    def test_calculate_shape(self, sample_data):
        """Test ATRKijunSen returns correct shape."""
        open_p, high, low, close, volume = sample_data
        indicator = ATRKijunSen()
        result = indicator.calculate(open_p, high, low, close, volume)

        assert result.shape == close.shape

    def test_calculate_with_default_params(self, sample_data):
        """Test ATRKijunSen with default parameters."""
        open_p, high, low, close, volume = sample_data
        indicator = ATRKijunSen()
        result = indicator.calculate(open_p, high, low, close, volume)

        # Check that values exist
        assert np.sum(~np.isnan(result)) > 0


class TestKeltnerChannel:
    """Test Keltner Channel indicator."""

    def test_initialization(self, sample_data):
        """Test KeltnerChannel initialization."""
        indicator = KeltnerChannel()

        assert indicator.name == "KeltnerChannel"
        assert indicator.type == "volatility"

    def test_calculate_shape(self, sample_data):
        """Test KeltnerChannel returns correct shape."""
        open_p, high, low, close, volume = sample_data
        indicator = KeltnerChannel()
        result = indicator.calculate(open_p, high, low, close, volume)

        assert result.shape == close.shape

    def test_calculate_with_default_params(self, sample_data):
        """Test KeltnerChannel with default parameters."""
        open_p, high, low, close, volume = sample_data
        indicator = KeltnerChannel()
        result = indicator.calculate(open_p, high, low, close, volume)

        # Check that non-NaN values exist
        assert np.sum(~np.isnan(result)) > 0

        # Check that first values are NaN (warmup period)
        assert np.isnan(result[:19]).all()


class TestDonchianChannel:
    """Test Donchian Channel indicator."""

    def test_initialization(self, sample_data):
        """Test DonchianChannel initialization."""
        indicator = DonchianChannel()

        assert indicator.name == "DonchianChannel"
        assert indicator.type == "volatility"

    def test_calculate_shape(self, sample_data):
        """Test DonchianChannel returns correct shape."""
        open_p, high, low, close, volume = sample_data
        indicator = DonchianChannel()
        result = indicator.calculate(open_p, high, low, close, volume)

        assert result.shape == close.shape

    def test_calculate_with_default_period(self, sample_data):
        """Test DonchianChannel with default period."""
        open_p, high, low, close, volume = sample_data
        indicator = DonchianChannel()
        result = indicator.calculate(open_p, high, low, close, volume, period=20)

        # Check that non-NaN values exist
        assert np.sum(~np.isnan(result)) > 0

        # Check that first 'period-1' values are NaN
        assert np.isnan(result[:19]).all()

    def test_donchian_within_bounds(self, sample_data):
        """Test that Donchian middle line is within high/low bounds."""
        open_p, high, low, close, volume = sample_data
        indicator = DonchianChannel()
        result = indicator.calculate(open_p, high, low, close, volume, period=20)

        # For valid indices, check that result is reasonable
        for i in range(20, len(result)):
            if not np.isnan(result[i]):
                # Result should be between low and high (roughly)
                assert result[i] >= low[i] - 5  # Allow some tolerance
                assert result[i] <= high[i] + 5


class TestBollingerBands:
    """Test Bollinger Bands indicator."""

    def test_initialization(self, sample_data):
        """Test BollingerBands initialization."""
        indicator = BollingerBands()

        assert indicator.name == "BollingerBands"
        assert indicator.type == "volatility"

    def test_calculate_shape(self, sample_data):
        """Test BollingerBands returns correct shape."""
        open_p, high, low, close, volume = sample_data
        indicator = BollingerBands()
        result = indicator.calculate(open_p, high, low, close, volume)

        assert result.shape == close.shape

    def test_calculate_with_default_params(self, sample_data):
        """Test BollingerBands with default parameters."""
        open_p, high, low, close, volume = sample_data
        indicator = BollingerBands()
        result = indicator.calculate(open_p, high, low, close, volume)

        # Check that non-NaN values exist
        assert np.sum(~np.isnan(result)) > 0

        # Check that first 'period-1' values are NaN
        assert np.isnan(result[:19]).all()

    def test_bollinger_bands_sma_calculation(self, sample_data):
        """Test that Bollinger Bands middle line is SMA."""
        open_p, high, low, close, volume = sample_data
        indicator = BollingerBands()
        result = indicator.calculate(open_p, high, low, close, volume, period=20)

        # Manually calculate SMA for one point and verify
        idx = 50
        expected_sma = np.mean(close[idx - 19:idx + 1])
        assert_allclose(result[idx], expected_sma, rtol=1e-10)
