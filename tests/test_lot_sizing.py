
import sys
import unittest
from unittest.mock import MagicMock, patch

# Mock MetaTrader5 before importing dependent modules
# Note: pandas and numpy should NOT be mocked globally as they are core dependencies
# and mocking them breaks other tests (e.g. numpy.testing)
mt5_mock = MagicMock()
sys.modules['MetaTrader5'] = mt5_mock

# Now we can import the module under test
from execution.portfolio_executor import PortfolioExecutor

class TestPortfolioExecutorLotSizing(unittest.TestCase):

    def setUp(self):
        # Patch load_config to avoid file I/O and strategy init
        with patch('execution.portfolio_executor.PortfolioExecutor._load_config') as mock_load, \
             patch('execution.portfolio_executor.PortfolioExecutor._init_strategies'):

            mock_load.return_value = {'strategies': []}
            self.executor = PortfolioExecutor("dummy_config.json")

        # Mock the MT5 client inside executor
        self.executor.mt5_client = MagicMock()

    def test_calculate_lot_size_standard(self):
        # Setup mocks
        self.executor.mt5_client.get_account_info.return_value = {'equity': 10000.0}

        symbol_info = MagicMock()
        symbol_info.trade_tick_value = 1.0
        symbol_info.trade_tick_size = 0.00001
        symbol_info.point = 0.00001
        symbol_info.volume_min = 0.01
        symbol_info.volume_step = 0.01
        symbol_info.volume_max = 100.0

        mt5_mock.symbol_info.return_value = symbol_info

        # Risk 2% = 200. SL 50 pips (500 points). Loss = 500 * 1 = 500. Lots = 0.4.
        lots = self.executor._calculate_lot_size("EURUSD", 50.0, 0.02)

        self.assertEqual(lots, 0.40)

    def test_calculate_lot_size_min_fallback(self):
        self.executor.mt5_client.get_account_info.return_value = {'equity': 100.0}

        symbol_info = MagicMock()
        symbol_info.trade_tick_value = 1.0
        symbol_info.trade_tick_size = 0.00001
        symbol_info.point = 0.00001
        symbol_info.volume_min = 0.01
        symbol_info.volume_step = 0.01

        mt5_mock.symbol_info.return_value = symbol_info

        # Risk $2. Loss $500. Lots 0.004 -> 0.01 (min)
        lots = self.executor._calculate_lot_size("EURUSD", 50.0, 0.02)

        self.assertEqual(lots, 0.01)

    def test_calculate_lot_size_missing_data(self):
        self.executor.mt5_client.get_account_info.return_value = None
        lots = self.executor._calculate_lot_size("EURUSD", 50.0)
        self.assertEqual(lots, 0.01)

if __name__ == '__main__':
    unittest.main()
