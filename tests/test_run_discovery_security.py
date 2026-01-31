import sys
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Mock dependencies to avoid side effects during import
sys.modules['DiscoveryEngine'] = MagicMock()
sys.modules['DiscoveryEngine.health_check'] = MagicMock()
# sys.modules['pandas'] = MagicMock() # pandas is available in environment

# Import the module under test
from execution.run_discovery import run_stage, convert_to_strategy_factory, run_strategy_factory

# Cleanup DiscoveryEngine mock to prevent polluting other tests (like test_atomic_json.py)
if 'DiscoveryEngine' in sys.modules:
    del sys.modules['DiscoveryEngine']

class TestRunDiscoverySecurity(unittest.TestCase):
    def setUp(self):
        # Mock dependencies in sys.modules
        self.modules_patcher = patch.dict(sys.modules, {
            'DiscoveryEngine': MagicMock(),
            'DiscoveryEngine.health_check': MagicMock(),
            'pandas': MagicMock()
        })
        self.modules_patcher.start()

        # Import the module under test dynamically
        import execution.run_discovery
        self.module = execution.run_discovery

    def tearDown(self):
        self.modules_patcher.stop()
        # Force reload on next run if needed (though patch.dict handles sys.modules restoration)
        if 'execution.run_discovery' in sys.modules:
            del sys.modules['execution.run_discovery']

    def test_run_stage_security(self):
        """Test that run_stage uses secure subprocess calls (no shell=True)"""
        with patch('execution.run_discovery.subprocess.run') as mock_run:
            config_path = "/tmp/config.json"
            script = "myscript.py"
            description = "Test Stage"

            # Act
            self.module.run_stage(config_path, script, description)

            # Assert
            self.assertTrue(mock_run.called)
            args, kwargs = mock_run.call_args

            # Expectation: Command is a list, shell is False
            command_arg = args[0]
            self.assertIsInstance(command_arg, list, f"Command should be a list to avoid shell injection. Got: {command_arg}")
            self.assertFalse(kwargs.get('shell', False), "shell=True should not be used")

            # Check command structure
            self.assertEqual(command_arg[0], sys.executable)
            self.assertEqual(command_arg[1], f"DiscoveryEngine/{script}")
            self.assertIn("--config", command_arg)
            self.assertIn(config_path, command_arg)

    def test_convert_to_strategy_factory_security(self):
        """Test that convert_to_strategy_factory uses secure subprocess calls"""
        with patch('execution.run_discovery.subprocess.run') as mock_run:
            # Mock Path.exists to pass checks
            with patch('pathlib.Path.exists', return_value=True), \
                 patch('pathlib.Path.mkdir'):

                self.module.convert_to_strategy_factory("crypto", "H1")

                self.assertTrue(mock_run.called)
                args, kwargs = mock_run.call_args

                command_arg = args[0]
                self.assertIsInstance(command_arg, list, f"Command should be a list. Got: {command_arg}")
                self.assertFalse(kwargs.get('shell', False), "shell=True should not be used")
                self.assertEqual(command_arg[0], sys.executable)
                self.assertEqual(command_arg[1], "execution/convert_discovery_to_strategies.py")
                self.assertIn("--timeframe", command_arg)
                self.assertIn("H1", command_arg)

    def test_run_strategy_factory_security(self):
        """Test that run_strategy_factory uses secure subprocess calls"""
        with patch('execution.run_discovery.subprocess.run') as mock_run:
            # Mock Path.exists to pass checks
            with patch('pathlib.Path.exists', return_value=True):

                self.module.run_strategy_factory("crypto", "H1")

                self.assertTrue(mock_run.called)
                args, kwargs = mock_run.call_args

                command_arg = args[0]
                self.assertIsInstance(command_arg, list, f"Command should be a list. Got: {command_arg}")
                self.assertFalse(kwargs.get('shell', False), "shell=True should not be used")
                self.assertEqual(command_arg[0], sys.executable)
                self.assertEqual(command_arg[1], "StrategyFactory/run_batch_backtest.py")
                self.assertIn("--timeframe", command_arg)
                self.assertIn("H1", command_arg)

if __name__ == '__main__':
    unittest.main()
