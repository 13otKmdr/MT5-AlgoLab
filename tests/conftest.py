"""
Pytest configuration and fixtures for MT5-AlgoLab tests.

This file provides common fixtures and mocks for testing.
"""

import sys
import pytest
from unittest.mock import MagicMock, Mock
import types

# Mock MetaTrader5 module before any imports
mt5_mock = MagicMock()

# Create mock objects for MT5 constants and functions
mt5_mock.symbol_info = Mock(return_value=None)
mt5_mock.symbol_info_tick = Mock(return_value=None)
mt5_mock.copy_rates_from_pos = Mock(return_value=None)
mt5_mock.copy_rates_from = Mock(return_value=None)
mt5_mock.copy_rates_range = Mock(return_value=None)
mt5_mock.order_send = Mock(return_value=None)
mt5_mock.positions_get = Mock(return_value=[])
mt5_mock.position_get = Mock(return_value=None)
mt5_mock.history_orders_get = Mock(return_value=[])
mt5_mock.history_deals_get = Mock(return_value=[])
mt5_mock.initialize = Mock(return_value=True)
mt5_mock.shutdown = Mock(return_value=None)
mt5_mock.terminal_info = Mock(return_value=None)
mt5_mock.account_info = Mock(return_value=None)

# Add MT5 constants
mt5_mock.TIMEFRAME_M1 = 1
mt5_mock.TIMEFRAME_M5 = 5
mt5_mock.TIMEFRAME_M15 = 15
mt5_mock.TIMEFRAME_M30 = 30
mt5_mock.TIMEFRAME_H1 = 60
mt5_mock.TIMEFRAME_H4 = 240
mt5_mock.TIMEFRAME_D1 = 1440

# Trade action types
mt5_mock.TRADE_ACTION_DEAL = 1
mt5_mock.TRADE_ACTION_PENDING = 5

# Order types
mt5_mock.ORDER_TYPE_BUY = 0
mt5_mock.ORDER_TYPE_SELL = 1
mt5_mock.ORDER_TYPE_BUY_LIMIT = 2
mt5_mock.ORDER_TYPE_SELL_LIMIT = 3
mt5_mock.ORDER_TYPE_BUY_STOP = 4
mt5_mock.ORDER_TYPE_SELL_STOP = 5

# Order filling types
mt5_mock.ORDER_FILLING_FOK = 0
mt5_mock.ORDER_FILLING_IOC = 1
mt5_mock.ORDER_FILLING_RETURN = 2

# Order time types
mt5_mock.ORDER_TIME_GTC = 0
mt5_mock.ORDER_TIME_DAY = 1

# Position types
mt5_mock.POSITION_TYPE_BUY = 0
mt5_mock.POSITION_TYPE_SELL = 1

# Trade direction
mt5_mock.TRADE_DIR_IN = 0
mt5_mock.TRADE_DIR_OUT = 1

# Install the mock
sys.modules['MetaTrader5'] = mt5_mock

# Now we can safely import other modules
import numpy as np


@pytest.fixture(scope="session")
def mock_mt5():
    """Mock MetaTrader5 module for testing."""
    return mt5_mock


@pytest.fixture(scope="session")
def sample_price_data_100():
    """Generate sample price data for testing (100 bars)."""
    np.random.seed(42)
    base_price = 1.1000
    trend = np.linspace(0, 0.01, 100)
    noise = np.random.randn(100) * 0.0005

    close = base_price + trend + noise
    high = close + np.abs(np.random.randn(100) * 0.0003)
    low = close - np.abs(np.random.randn(100) * 0.0003)
    open_price = np.roll(close, 1)
    open_price[0] = close[0]

    return {
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': np.random.randint(1000, 10000, 100)
    }


@pytest.fixture(scope="session")
def sample_ohlc_data():
    """Generate synthetic OHLC data for testing."""
    np.random.seed(42)
    n = 100

    # Generate monotonically increasing prices with some noise
    close = np.cumsum(np.random.randn(n) * 0.001) + 1.1000
    open_price = np.roll(close, 1)
    open_price[0] = 1.1000
    high = np.maximum(open_price, close) + np.abs(np.random.randn(n)) * 0.0005
    low = np.minimum(open_price, close) - np.abs(np.random.randn(n)) * 0.0005

    return {
        'open': open_price,
        'high': high,
        'low': low,
        'close': close,
        'volume': np.random.randint(100, 1000, n)
    }


@pytest.fixture(autouse=True)
def mock_database_files(tmp_path, monkeypatch):
    """
    Create mock database files for testing.

    This fixture automatically creates the required database files that
    BaselineAnalyzer tries to read. It prevents FileNotFoundError in tests.
    """
    # Create the database directory in the actual project location
    from pathlib import Path
    project_root = Path(__file__).parent.parent
    db_dir = project_root / "DiscoveryEngine" / "database"
    db_dir.mkdir(parents=True, exist_ok=True)

    # Create empty confirmation analysis file if it doesn't exist
    conf_file = db_dir / "confirmation_analysis_H1.json"
    if not conf_file.exists():
        conf_file.write_text("{}")

    trig_file = db_dir / "trigger_analysis_H1.json"
    if not trig_file.exists():
        trig_file.write_text("{}")

    vol_file = db_dir / "volume_analysis_H1.json"
    if not vol_file.exists():
        vol_file.write_text("{}")

    # Fix FileNotFoundError in test_volume_analyzer.py
    base_file = db_dir / "baseline_analysis_H1.json"
    if not base_file.exists():
        base_file.write_text("{}")

    yield db_dir


def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "slow: Slow-running tests")
    config.addinivalue_line("markers", "indicator: Tests for indicator functions")
    config.addinivalue_line("markers", "discovery: Tests for discovery engine")
    config.addinivalue_line("markers", "backtesting: Tests for backtesting")
