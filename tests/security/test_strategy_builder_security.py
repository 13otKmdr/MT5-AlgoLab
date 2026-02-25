
import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add project root to sys.path
sys.path.append(os.getcwd())

# Mock dependencies before import
sys.modules['yfinance'] = MagicMock()
sys.modules['pandas'] = MagicMock()
sys.modules['numpy'] = MagicMock()

# Import the service
try:
    from web.services.strategy_builder import StrategyBuilderService
except ImportError:
    # In case import fails due to other deps, we mock them
    pass

class TestStrategyBuilderSecurity(unittest.TestCase):
    """Security tests for StrategyBuilderService"""

    @patch('web.services.strategy_builder.StrategyBuilderService.fetch_price_data')
    def test_no_traceback_in_response(self, mock_fetch):
        """Test that exception tracebacks are not exposed in API response"""

        # Simulate a critical failure
        mock_fetch.side_effect = ValueError("Critical system failure")

        config = {
            "symbol": "TEST",
            "timeframe": "H1",
            "bars": 10
        }

        # Run backtest
        result = StrategyBuilderService.run_backtest(config)

        # assertions
        self.assertFalse(result['success'])
        self.assertEqual(result['error'], "Critical system failure")

        # This assertion should FAIL before the fix
        if 'traceback' in result:
             self.fail("Traceback IS exposed in response (VULNERABILITY CONFIRMED)")

        self.assertNotIn('traceback', result, "Traceback should not be exposed in response")

if __name__ == "__main__":
    unittest.main()
