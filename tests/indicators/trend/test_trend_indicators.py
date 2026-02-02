"""Tests for trend indicators."""
import pytest
import numpy as np
from numpy.testing import assert_allclose

from DiscoveryEngine.indicators.trend.HMA import HMA
from DiscoveryEngine.indicators.trend.supertrend import supertrend
from DiscoveryEngine.indicators.trend.JMA import JMA


class TestHMA:
    """Test Hull Moving Average indicator."""

    @pytest.fixture
    def sample_data(self):
        """Create sample OHLCV data."""
        n = 50
        np.random.seed(42)
        return {
            'open_p': np.cumsum(np.random.randn(n)) + 100,
            'high': np.cumsum(np.random.randn(n)) + 102,
            'low': np.cumsum(np.random.randn(n)) + 98,
            'close': np.cumsum(np.random.randn(n)) + 100,
            'volume': np.random.randint(1000, 10000, n)
        }

    def test_hma_initialization(self):
        """Test HMA indicator initialization."""
        hma = HMA()
        assert hma.name == 'HMA'
        assert hma.type == 'baseline'

    def test_hma_calculate_shape(self, sample_data):
        """Test HMA returns correct shape."""
        hma = HMA()
        result = hma.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_hma_warmup_period(self, sample_data):
        """Test HMA has proper warmup period with NaN values."""
        hma = HMA()
        result = hma.calculate(**sample_data, InpPeriod=21)

        # First values should be NaN (insufficient data)
        assert np.isnan(result[:15]).any()

    def test_hma_valid_values(self, sample_data):
        """Test HMA produces valid values after warmup."""
        hma = HMA()
        result = hma.calculate(**sample_data, InpPeriod=21)

        # Check that non-NaN values are finite
        valid_values = result[~np.isnan(result)]
        assert np.all(np.isfinite(valid_values))

    def test_hma_custom_period(self, sample_data):
        """Test HMA with custom period."""
        hma = HMA()
        result_short = hma.calculate(**sample_data, InpPeriod=10)
        result_long = hma.calculate(**sample_data, InpPeriod=30)

        # Different periods should produce different results
        assert not np.allclose(result_short, result_long, equal_nan=True)


class TestSupertrend:
    """Test Supertrend indicator."""

    @pytest.fixture
    def sample_data(self):
        """Create sample OHLCV data."""
        n = 50
        np.random.seed(42)
        return {
            'open_p': np.cumsum(np.random.randn(n)) + 100,
            'high': np.cumsum(np.random.randn(n)) + 102,
            'low': np.cumsum(np.random.randn(n)) + 98,
            'close': np.cumsum(np.random.randn(n)) + 100,
            'volume': np.random.randint(1000, 10000, n)
        }

    def test_supertrend_initialization(self):
        """Test Supertrend indicator initialization."""
        st = supertrend()
        assert st.name == 'supertrend'
        assert st.type == 'baseline'

    def test_supertrend_calculate_shape(self, sample_data):
        """Test Supertrend returns correct shape."""
        st = supertrend()
        result = st.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape


class TestJMA:
    """Test JMA indicator."""

    @pytest.fixture
    def sample_data(self):
        """Create sample OHLCV data."""
        n = 50
        np.random.seed(42)
        return {
            'open_p': np.cumsum(np.random.randn(n)) + 100,
            'high': np.cumsum(np.random.randn(n)) + 102,
            'low': np.cumsum(np.random.randn(n)) + 98,
            'close': np.cumsum(np.random.randn(n)) + 100,
            'volume': np.random.randint(1000, 10000, n)
        }

    def test_jma_initialization(self):
        """Test JMA indicator initialization."""
        jma = JMA()
        assert jma.name == 'JMA'
        assert jma.type == 'baseline'

    def test_jma_calculate_shape(self, sample_data):
        """Test JMA returns correct shape."""
        jma = JMA()
        result = jma.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape
