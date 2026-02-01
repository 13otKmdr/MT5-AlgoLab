import sys
import os
import time
import unittest
from unittest.mock import MagicMock, patch
import numpy as np
import pandas as pd

# Add project root to path
sys.path.append(os.getcwd())
# Add DiscoveryEngine to path so internal imports like 'from bridge...' work
sys.path.append(os.path.join(os.getcwd(), 'DiscoveryEngine'))

# MetaTrader5 is already mocked globally in tests/conftest.py
if 'MetaTrader5' not in sys.modules:
    sys.modules['MetaTrader5'] = MagicMock()

# Now imports
# We import main directly because adding DiscoveryEngine to path makes 'main' a top level module
# But we want to refer to it as DiscoveryEngine.main if possible, but that causes issues if internal imports differ.
# Let's try importing as if we are inside DiscoveryEngine
try:
    import main as engine_main
    from main import DiscoveryEngine
except ImportError:
    # Fallback
    from DiscoveryEngine.main import DiscoveryEngine

class BenchmarkDiscovery(unittest.TestCase):
    def test_performance(self):
        # Config
        n_triggers = 10
        n_confirmations = 10
        n_bars = 1000

        triggers = [{"name": "RSI", "parameters": [14]} for _ in range(n_triggers)]
        confirmations = [{"name": "CCI", "parameters": [20]} for _ in range(n_confirmations)]

        config = {
            "symbols": ["EURUSD"],
            "timeframe": "H1",
            "triggers": triggers,
            "confirmations": confirmations,
            "use_bridge_too_far": False,
            "use_one_candle_rule": False
        }

        # Mocking
        # Since we imported 'main', we patch 'main.MT5Client'
        # If we imported 'DiscoveryEngine.main', we would patch that.
        # Let's check which one we got.
        target_module = DiscoveryEngine.__module__
        print(f"Target module for patching: {target_module}")

        with patch(f'{target_module}.MT5Client') as MockClient, \
             patch('sqlite3.connect') as mock_sql, \
             patch(f'{target_module}.StrategyValidator') as MockValidator, \
             patch(f'{target_module}.PerformanceCalculator') as MockCalc:

            # Setup MT5 Client Mock
            client_instance = MockClient.return_value
            client_instance.connect.return_value = True

            # Mock get_price_data
            df = pd.DataFrame({
                'close': np.random.rand(n_bars),
                'high': np.random.rand(n_bars),
                'low': np.random.rand(n_bars),
                'open': np.random.rand(n_bars),
                'tick_volume': np.random.rand(n_bars)
            })
            client_instance.get_price_data.return_value = df

            # Mock get_indicator_data
            stats = {'calls': 0}

            def get_indicator_side_effect(*args, **kwargs):
                stats['calls'] += 1
                return np.random.rand(n_bars)

            client_instance.get_indicator_data.side_effect = get_indicator_side_effect

            # Setup Engine
            with patch('builtins.open', new_callable=MagicMock):
                engine = DiscoveryEngine(config_path="dummy.json")

            engine.config = config
            engine.validator = MockValidator.return_value
            engine.validator.test_strategy_combination.return_value = {}

            # Run
            print(f"Starting Benchmark with {n_triggers} triggers and {n_confirmations} confirmations...")
            start_time = time.time()
            engine.run_discovery(data_count=n_bars)
            end_time = time.time()

            print(f"\n--- Benchmark Results ---")
            print(f"Triggers: {n_triggers}")
            print(f"Confirmations: {n_confirmations}")
            print(f"Total Calls to get_indicator_data: {stats['calls']}")
            print(f"Execution Time: {end_time - start_time:.4f}s")

            expected_calls = n_triggers + n_confirmations
            self.assertEqual(stats['calls'], expected_calls)
            return stats['calls']

if __name__ == '__main__':
    unittest.main()
