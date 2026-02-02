"""
Pytest configuration and fixtures for MT5-AlgoLab tests.

This file provides common fixtures and mocks for testing.
"""

import sys
import pytest
from unittest.mock import MagicMock, Mock
import types
import numpy as np

# Mock MetaTrader5 module before any imports
mt5_mock = MagicMock()

# --- Create Mock Data Structures ---

# Account Info Mock
class MockAccountInfo:
    def __init__(self):
        self.login = 123456
        self.trade_mode = 0
        self.leverage = 100
        self.limit_orders = 200
        self.margin_so_mode = 0
        self.trade_allowed = True
        self.trade_expert = True
        self.margin_mode = 0
        self.currency_digits = 2
        self.fifo_close = False
        self.balance = 10000.0
        self.credit = 0.0
        self.profit = 0.0
        self.equity = 10000.0
        self.margin = 0.0
        self.margin_free = 10000.0
        self.margin_level = 0.0
        self.margin_so_call = 50.0
        self.margin_so_so = 30.0
        self.margin_initial = 0.0
        self.margin_maintenance = 0.0
        self.assets = 0.0
        self.liabilities = 0.0
        self.commission_blocked = 0.0
        self.name = "Demo User"
        self.server = "MetaQuotes-Demo"
        self.currency = "USD"
        self.company = "MetaQuotes Software Corp."

    def _asdict(self):
        return self.__dict__

# Symbol Info Mock
class MockSymbolInfo:
    def __init__(self, name):
        self.name = name
        self.digits = 5
        self.point = 0.00001
        self.trade_tick_size = 0.00001
        self.trade_contract_size = 100000.0
        self.volume_min = 0.01
        self.volume_max = 100.0
        self.volume_step = 0.01
        self.bid = 1.1000
        self.ask = 1.1002
        self.spread = 20
        self.trade_mode = 4  # FULL
        self.path = f"Forex\\{name}"
        self.trade_calc_mode = 0 # FOREX

    def _asdict(self):
        return self.__dict__

# --- Configure Mock Functions ---

mt5_mock.symbol_info = Mock(side_effect=lambda name: MockSymbolInfo(name))
mt5_mock.symbol_info_tick = Mock(return_value=Mock(bid=1.1000, ask=1.1002, time=1672531200))

# Mock copy_rates to return valid numpy array instead of None/Empty
def mock_copy_rates(*args, **kwargs):
    # args: symbol, timeframe, start_pos, count
    count = args[3] if len(args) > 3 else 100
    if kwargs.get('count'): count = kwargs['count']

    # Generate structured array as MT5 does
    dtype = [('time', '<i8'), ('open', '<f8'), ('high', '<f8'), ('low', '<f8'),
             ('close', '<f8'), ('tick_volume', '<i8'), ('spread', '<i4'), ('real_volume', '<i8')]

    data = np.zeros(count, dtype=dtype)
    base_price = 1.1000
    for i in range(count):
        data[i]['time'] = 1672531200 + (i * 3600)
        data[i]['open'] = base_price + (i * 0.0001)
        data[i]['close'] = base_price + ((i+1) * 0.0001)
        data[i]['high'] = max(data[i]['open'], data[i]['close']) + 0.0005
        data[i]['low'] = min(data[i]['open'], data[i]['close']) - 0.0005
        data[i]['tick_volume'] = 100 + i
        data[i]['spread'] = 10
        data[i]['real_volume'] = 0

    return data

mt5_mock.copy_rates_from_pos = Mock(side_effect=mock_copy_rates)
mt5_mock.copy_rates_from = Mock(side_effect=mock_copy_rates)
mt5_mock.copy_rates_range = Mock(side_effect=mock_copy_rates)

mt5_mock.order_send = Mock(return_value=Mock(retcode=10009, deal=12345, order=67890, comment="Request executed"))
mt5_mock.positions_get = Mock(return_value=())
mt5_mock.position_get = Mock(return_value=())
mt5_mock.history_orders_get = Mock(return_value=())
mt5_mock.history_deals_get = Mock(return_value=())
mt5_mock.initialize = Mock(return_value=True)
mt5_mock.shutdown = Mock(return_value=True)
mt5_mock.terminal_info = Mock(return_value=Mock(connected=True, trade_allowed=True))
mt5_mock.account_info = Mock(return_value=MockAccountInfo())
mt5_mock.symbols_get = Mock(return_value=[MockSymbolInfo("EURUSD"), MockSymbolInfo("GBPUSD")])
mt5_mock.symbol_select = Mock(return_value=True)
mt5_mock.last_error = Mock(return_value=(1, "Success"))

# Add MT5 constants
mt5_mock.TIMEFRAME_M1 = 1
mt5_mock.TIMEFRAME_M5 = 5
mt5_mock.TIMEFRAME_M15 = 15
mt5_mock.TIMEFRAME_M30 = 30
mt5_mock.TIMEFRAME_H1 = 60
mt5_mock.TIMEFRAME_H4 = 240
mt5_mock.TIMEFRAME_D1 = 1440
mt5_mock.TIMEFRAME_W1 = 10080
mt5_mock.TIMEFRAME_MN1 = 43200

# Trade action types
mt5_mock.TRADE_ACTION_DEAL = 1
mt5_mock.TRADE_ACTION_PENDING = 5
mt5_mock.TRADE_ACTION_SLTP = 6
mt5_mock.TRADE_ACTION_MODIFY = 7
mt5_mock.TRADE_ACTION_REMOVE = 8
mt5_mock.TRADE_ACTION_CLOSE_BY = 10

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
mt5_mock.ORDER_TIME_SPECIFIED = 2

# Position types
mt5_mock.POSITION_TYPE_BUY = 0
mt5_mock.POSITION_TYPE_SELL = 1

# Trade direction
mt5_mock.TRADE_DIR_IN = 0
mt5_mock.TRADE_DIR_OUT = 1

# Trade return codes
mt5_mock.TRADE_RETCODE_DONE = 10009
mt5_mock.TRADE_RETCODE_PLACED = 10008

# Install the mock
sys.modules['MetaTrader5'] = mt5_mock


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
