import sys
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Mock dependencies to avoid side effects during import
# We must mock MetaTrader5 to allow DiscoveryEngine imports to succeed
sys.modules['MetaTrader5'] = MagicMock()
sys.modules['pandas'] = MagicMock()
# Mock health_check specifically if needed, but DO NOT mock the entire DiscoveryEngine package
# as it breaks other tests (like test_atomic_json) that rely on DiscoveryEngine.utils
sys.modules['DiscoveryEngine.health_check'] = MagicMock()

# Import the module under test
from execution.run_discovery import run_stage, convert_to_strategy_factory, run_strategy_factory

class TestRunDiscoverySecurity(unittest.TestCase):

    @patch('execution.run_discovery.subprocess.run')
    def test_run_stage_security(self, mock_run):
        """Test that run_stage uses secure subprocess calls (no shell=True)"""
        config_path = "/tmp/config.json"
        script = "myscript.py"
        description = "Test Stage"

        # Act
        run_stage(config_path, script, description)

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

    @patch('execution.run_discovery.subprocess.run')
    def test_convert_to_strategy_factory_security(self, mock_run):
        """Test that convert_to_strategy_factory uses secure subprocess calls"""
        # Mock Path.exists to pass checks
        with patch('pathlib.Path.exists', return_value=True), \
             patch('pathlib.Path.mkdir'):

            convert_to_strategy_factory("crypto", "H1")

            self.assertTrue(mock_run.called)
            args, kwargs = mock_run.call_args

            command_arg = args[0]
            self.assertIsInstance(command_arg, list, f"Command should be a list. Got: {command_arg}")
            self.assertFalse(kwargs.get('shell', False), "shell=True should not be used")
            self.assertEqual(command_arg[0], sys.executable)
            self.assertEqual(command_arg[1], "execution/convert_discovery_to_strategies.py")
            self.assertIn("--timeframe", command_arg)
            self.assertIn("H1", command_arg)

    @patch('execution.run_discovery.subprocess.run')
    def test_run_strategy_factory_security(self, mock_run):
        """Test that run_strategy_factory uses secure subprocess calls"""
        # Mock Path.exists to pass checks
        with patch('pathlib.Path.exists', return_value=True):

            run_strategy_factory("crypto", "H1")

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
