"""Tests for trend indicators in Wave 1.

Tests trend indicators including HMA, JMA, ALMA, Supertrend, T3 MA,
McGinley variants, EDSMA, LSMA, VAMA, VIDYA, and other trend indicators.
"""
import pytest
import numpy as np
from numpy.testing import assert_allclose

from DiscoveryEngine.indicators.trend.HMA import HMA
from DiscoveryEngine.indicators.trend.supertrend import supertrend
from DiscoveryEngine.indicators.trend.JMA import JMA
from DiscoveryEngine.indicators.trend.ALMA import ALMA
from DiscoveryEngine.indicators.trend.EDSMA import EDSMA
from DiscoveryEngine.indicators.trend.LSMA import LSMA
from DiscoveryEngine.indicators.trend.T3_MA import T3_MA
from DiscoveryEngine.indicators.trend.McGinley import MCGINLEY
from DiscoveryEngine.indicators.trend.VAMA import VAMA
from DiscoveryEngine.indicators.trend.Vidya import VIDYA
from DiscoveryEngine.indicators.trend.TrendMagic import TRENDMAGIC
from DiscoveryEngine.indicators.trend.WaveTrend import WAVETREND


# Sample data fixture
@pytest.fixture
def sample_data():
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


@pytest.fixture
def simple_data():
    """Create simple sequential OHLCV data for testing."""
    n = 20
    return {
        'open_p': np.arange(1, n + 1, dtype=float),
        'high': np.arange(1, n + 1, dtype=float) + 0.5,
        'low': np.arange(1, n + 1, dtype=float) - 0.5,
        'close': np.arange(1, n + 1, dtype=float),
        'volume': np.full(n, 1000)
    }


# ============================================================================
# HMA Tests (Hull Moving Average - Fully Implemented)
# ============================================================================
class TestHMA:
    """Test Hull Moving Average indicator."""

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

    def test_hma_empty_input(self):
        """Test HMA with empty input."""
        hma = HMA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = hma.calculate(**empty_data)
        assert len(result) == 0

    def test_hma_small_data(self):
        """Test HMA with data smaller than period."""
        hma = HMA()
        small_data = {
            'open_p': np.array([100.0, 101.0, 102.0]),
            'high': np.array([100.5, 101.5, 102.5]),
            'low': np.array([99.5, 100.5, 101.5]),
            'close': np.array([100.0, 101.0, 102.0]),
            'volume': np.array([1000, 1100, 1200])
        }

        result = hma.calculate(**small_data, InpPeriod=21)
        # Should return all NaN when data is smaller than period
        assert np.all(np.isnan(result))

    def test_hma_range(self, simple_data):
        """Test HMA values are within reasonable range."""
        hma = HMA()
        result = hma.calculate(**simple_data, InpPeriod=9)

        # Valid values should be within data range
        valid_values = result[~np.isnan(result)]
        if len(valid_values) > 0:
            assert np.all(valid_values >= simple_data['close'].min() - 5)
            assert np.all(valid_values <= simple_data['close'].max() + 5)


# ============================================================================
# Supertrend Tests
# ============================================================================
class TestSupertrend:
    """Test Supertrend indicator."""

    def test_supertrend_initialization(self):
        """Test Supertrend indicator initialization."""
        st = supertrend()
        assert st.name == 'SUPERTREND'
        assert st.type == 'baseline'

    def test_supertrend_calculate_shape(self, sample_data):
        """Test Supertrend returns correct shape."""
        st = supertrend()
        result = st.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_supertrend_custom_parameters(self, sample_data):
        """Test Supertrend with custom parameters."""
        st = supertrend()
        result = st.calculate(**sample_data, Periode=14, Multiplier=2.5)

        assert result.shape == sample_data['close'].shape

    def test_supertrend_empty_input(self):
        """Test Supertrend with empty input."""
        st = supertrend()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = st.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# JMA Tests
# ============================================================================
class TestJMA:
    """Test JMA indicator."""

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

    def test_jma_custom_parameters(self, sample_data):
        """Test JMA with custom parameters."""
        jma = JMA()
        result = jma.calculate(**sample_data, InpLength=14, InpPhase=50, InpPower=2)

        assert result.shape == sample_data['close'].shape

    def test_jma_empty_input(self):
        """Test JMA with empty input."""
        jma = JMA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = jma.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# ALMA Tests
# ============================================================================
class TestALMA:
    """Test ALMA indicator."""

    def test_alma_initialization(self):
        """Test ALMA indicator initialization."""
        alma = ALMA()
        assert alma.name == 'ALMA'
        assert alma.type == 'baseline'

    def test_alma_calculate_shape(self, sample_data):
        """Test ALMA returns correct shape."""
        alma = ALMA()
        result = alma.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_alma_custom_parameters(self, sample_data):
        """Test ALMA with custom parameters."""
        alma = ALMA()
        result = alma.calculate(**sample_data, inp_length=12, inp_sigma=6, inp_offset=0.85)

        assert result.shape == sample_data['close'].shape

    def test_alma_empty_input(self):
        """Test ALMA with empty input."""
        alma = ALMA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = alma.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# EDSMA Tests
# ============================================================================
class TestEDSMA:
    """Test EDSMA indicator."""

    def test_edsma_initialization(self):
        """Test EDSMA indicator initialization."""
        edsma = EDSMA()
        assert edsma.name == 'EDSMA'
        assert edsma.type == 'baseline'

    def test_edsma_calculate_shape(self, sample_data):
        """Test EDSMA returns correct shape."""
        edsma = EDSMA()
        result = edsma.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_edsma_custom_parameters(self, sample_data):
        """Test EDSMA with custom parameters."""
        edsma = EDSMA()
        result = edsma.calculate(**sample_data, InpLength=20, InpSSFLength=22)

        assert result.shape == sample_data['close'].shape

    def test_edsma_empty_input(self):
        """Test EDSMA with empty input."""
        edsma = EDSMA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = edsma.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# LSMA Tests
# ============================================================================
class TestLSMA:
    """Test LSMA indicator."""

    def test_lsma_initialization(self):
        """Test LSMA indicator initialization."""
        lsma = LSMA()
        assert lsma.name == 'LSMA'
        assert lsma.type == 'baseline'

    def test_lsma_calculate_shape(self, sample_data):
        """Test LSMA returns correct shape."""
        lsma = LSMA()
        result = lsma.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_lsma_custom_period(self, sample_data):
        """Test LSMA with custom period."""
        lsma = LSMA()
        result = lsma.calculate(**sample_data, InpPeriod=25)

        assert result.shape == sample_data['close'].shape

    def test_lsma_empty_input(self):
        """Test LSMA with empty input."""
        lsma = LSMA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = lsma.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# T3 MA Tests
# ============================================================================
class TestT3_MA:
    """Test T3 MA indicator."""

    def test_t3_ma_initialization(self):
        """Test T3 MA indicator initialization."""
        t3 = T3_MA()
        assert t3.name == 'T3_MA'
        assert t3.type == 'baseline'

    def test_t3_ma_calculate_shape(self, sample_data):
        """Test T3 MA returns correct shape."""
        t3 = T3_MA()
        result = t3.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_t3_ma_custom_parameters(self, sample_data):
        """Test T3 MA with custom parameters."""
        t3 = T3_MA()
        result = t3.calculate(**sample_data, InpPeriod=21, InpVolFactor=70)

        assert result.shape == sample_data['close'].shape

    def test_t3_ma_empty_input(self):
        """Test T3 MA with empty input."""
        t3 = T3_MA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = t3.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# McGinley Tests
# ============================================================================
class TestMcGinley:
    """Test McGinley indicator."""

    def test_mcginley_initialization(self):
        """Test McGinley indicator initialization."""
        mcg = MCGINLEY()
        assert mcg.name == 'MCGINLEY'
        assert mcg.type == 'baseline'

    def test_mcginley_calculate_shape(self, sample_data):
        """Test McGinley returns correct shape."""
        mcg = MCGINLEY()
        result = mcg.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_mcginley_custom_period(self, sample_data):
        """Test McGinley with custom period."""
        mcg = MCGINLEY()
        result = mcg.calculate(**sample_data, InpPeriod=20)

        assert result.shape == sample_data['close'].shape

    def test_mcginley_empty_input(self):
        """Test McGinley with empty input."""
        mcg = MCGINLEY()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = mcg.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# VAMA Tests
# ============================================================================
class TestVAMA:
    """Test VAMA indicator."""

    def test_vama_initialization(self):
        """Test VAMA indicator initialization."""
        vama = VAMA()
        assert vama.name == 'VAMA'
        assert vama.type == 'baseline'

    def test_vama_calculate_shape(self, sample_data):
        """Test VAMA returns correct shape."""
        vama = VAMA()
        result = vama.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_vama_custom_parameters(self, sample_data):
        """Test VAMA with custom parameters."""
        vama = VAMA()
        result = vama.calculate(**sample_data, InpPeriod=20, InpUseRealVolume=False)

        assert result.shape == sample_data['close'].shape

    def test_vama_empty_input(self):
        """Test VAMA with empty input."""
        vama = VAMA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = vama.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# VIDYA Tests
# ============================================================================
class TestVIDYA:
    """Test VIDYA indicator."""

    def test_vidya_initialization(self):
        """Test VIDYA indicator initialization."""
        vidya = VIDYA()
        assert vidya.name == 'VIDYA'
        assert vidya.type == 'baseline'

    def test_vidya_calculate_shape(self, sample_data):
        """Test VIDYA returns correct shape."""
        vidya = VIDYA()
        result = vidya.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_vidya_custom_parameters(self, sample_data):
        """Test VIDYA with custom parameters."""
        vidya = VIDYA()
        result = vidya.calculate(**sample_data, inpPeriod=14, inpPeriod2=0)

        assert result.shape == sample_data['close'].shape

    def test_vidya_empty_input(self):
        """Test VIDYA with empty input."""
        vidya = VIDYA()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = vidya.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# TrendMagic Tests
# ============================================================================
class TestTrendMagic:
    """Test TrendMagic indicator."""

    def test_trendmagic_initialization(self):
        """Test TrendMagic indicator initialization."""
        tm = TRENDMAGIC()
        assert tm.name == 'TRENDMAGIC'
        assert tm.type == 'baseline'

    def test_trendmagic_calculate_shape(self, sample_data):
        """Test TrendMagic returns correct shape."""
        tm = TRENDMAGIC()
        result = tm.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_trendmagic_custom_parameters(self, sample_data):
        """Test TrendMagic with custom parameters."""
        tm = TRENDMAGIC()
        result = tm.calculate(**sample_data, tm_period=21, tm_coeff=1.5)

        assert result.shape == sample_data['close'].shape

    def test_trendmagic_empty_input(self):
        """Test TrendMagic with empty input."""
        tm = TRENDMAGIC()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = tm.calculate(**empty_data)
        assert len(result) == 0


# ============================================================================
# WaveTrend Tests
# ============================================================================
class TestWaveTrend:
    """Test WaveTrend indicator."""

    def test_wavetrend_initialization(self):
        """Test WaveTrend indicator initialization."""
        wt = WAVETREND()
        assert wt.name == 'WAVETREND'
        assert wt.type == 'baseline'

    def test_wavetrend_calculate_shape(self, sample_data):
        """Test WaveTrend returns correct shape."""
        wt = WAVETREND()
        result = wt.calculate(**sample_data)

        assert result.shape == sample_data['close'].shape

    def test_wavetrend_empty_input(self):
        """Test WaveTrend with empty input."""
        wt = WAVETREND()
        empty_data = {
            'open_p': np.array([]),
            'high': np.array([]),
            'low': np.array([]),
            'close': np.array([]),
            'volume': np.array([])
        }

        result = wt.calculate(**empty_data)
        assert len(result) == 0
