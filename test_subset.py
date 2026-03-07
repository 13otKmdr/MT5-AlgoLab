import sys
import types
import warnings

warnings.filterwarnings("ignore")
import pydantic
import os

mt5_mock = types.ModuleType("MetaTrader5")
mt5_mock.initialize = lambda *args, **kwargs: True
mt5_mock.shutdown = lambda *args, **kwargs: True
mt5_mock.copy_rates_range = lambda *args, **kwargs: []
mt5_mock.TIMEFRAME_M1 = 1
mt5_mock.TIMEFRAME_M5 = 5
mt5_mock.TIMEFRAME_M15 = 15
mt5_mock.TIMEFRAME_M30 = 30
mt5_mock.TIMEFRAME_H1 = 16385
mt5_mock.TIMEFRAME_H4 = 16388
mt5_mock.TIMEFRAME_D1 = 16408
mt5_mock.TIMEFRAME_W1 = 16420
mt5_mock.TIMEFRAME_MN1 = 16424
sys.modules["MetaTrader5"] = mt5_mock

import pytest
# Run indicator specific tests
sys.exit(pytest.main([
    "tests/test_mapped_indicators.py",
    "-W", "ignore::UserWarning"
]))
