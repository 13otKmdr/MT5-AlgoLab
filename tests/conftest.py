"""
MT5 AlgoLab Test Configuration
========================================

This file provides common fixtures and mocks for testing.
"""

import sys
import pytest
from unittest.mock import MagicMock, Mock
import types
import numpy as np

# --- EARLY MOCKING FOR MT5 ---
# This must happen immediately on import to prevent ImportErrors during test collection
# when other modules import 'MetaTrader5' at top level.
if "MetaTrader5" not in sys.modules:
    mt5_mock = MagicMock()
    sys.modules["MetaTrader5"] = mt5_mock
else:
    mt5_mock = sys.modules["MetaTrader5"]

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
    
    def get(self, key, default=None):
        """Support dict-like get() method for compatibility."""
        return getattr(self, key, default)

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
mt5_mock.ORDER_TIME_SPECIFIED_DAY = 3

# Symbol properties
mt5_mock.SYMBOL_BID = 14
mt5_mock.SYMBOL_ASK = 15
mt5_mock.SYMBOL_POINT = 17
mt5_mock.SYMBOL_DIGITS = 18
mt5_mock.SYMBOL_SPREAD = 22
mt5_mock.SYMBOL_VOLUME_MIN = 33
mt5_mock.SYMBOL_VOLUME_MAX = 34
mt5_mock.SYMBOL_VOLUME_STEP = 35
mt5_mock.SYMBOL_TRADE_CONTRACT_SIZE = 49
mt5_mock.SYMBOL_TRADE_TICK_SIZE = 50

# Account properties
mt5_mock.ACCOUNT_BALANCE = 8
mt5_mock.ACCOUNT_EQUITY = 9
mt5_mock.ACCOUNT_PROFIT = 10
mt5_mock.ACCOUNT_MARGIN = 11
mt5_mock.ACCOUNT_MARGIN_FREE = 12
mt5_mock.ACCOUNT_MARGIN_LEVEL = 13

# Pytest fixtures
@pytest.fixture(scope="session", autouse=True)
def mock_mt5():
    """Mock the MetaTrader5 module for all tests."""
    # Ensure sys.modules is updated if somehow cleared
    if "MetaTrader5" not in sys.modules:
        sys.modules["MetaTrader5"] = mt5_mock
    yield mt5_mock

@pytest.fixture
def mock_mt5_account():
    """Provide a mock account info object."""
    return MockAccountInfo()

@pytest.fixture
def mock_mt5_symbol():
    """Provide a mock symbol info object."""
    return MockSymbolInfo("EURUSD")

@pytest.fixture
def sample_bar_data():
    """Generate sample OHLCV bar data for testing."""
    count = 100
    data = np.zeros(count, dtype=[
        ('time', '<i8'), ('open', '<f8'), ('high', '<f8'), ('low', '<f8'),
        ('close', '<f8'), ('tick_volume', '<i8'), ('spread', '<i4'), ('real_volume', '<i8')
    ])
    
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
