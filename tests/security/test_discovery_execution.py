import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from pathlib import Path

# Adjust path to import execution.run_discovery
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '../../'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Mock modules
sys.modules['DiscoveryEngine'] = MagicMock()
sys.modules['DiscoveryEngine.health_check'] = MagicMock()

from execution import run_discovery

# Cleanup DiscoveryEngine mock
if 'DiscoveryEngine' in sys.modules:
    del sys.modules['DiscoveryEngine']

class TestDiscoveryExecution(unittest.TestCase):
    def setUp(self):
        # Patch sys.modules to mock dependencies
        self.modules_patcher = patch.dict(sys.modules, {
            'DiscoveryEngine': MagicMock(),
            'DiscoveryEngine.health_check': MagicMock(),
            'pandas': MagicMock()  # Added pandas mock
        })
        self.modules_patcher.start()

        # Adjust path to import execution.run_discovery if needed
        # (Assuming pytest or environment sets pythonpath, but logic below preserves it)
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(current_dir, '../../'))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)

        # Import execution.run_discovery safely
        import execution.run_discovery
        self.run_discovery = execution.run_discovery

        self.patcher = patch('subprocess.run')
        self.mock_run = self.patcher.start()

        # Patch PROJECT_ROOT to simulate a path with spaces
        self.original_root = self.run_discovery.PROJECT_ROOT
        self.run_discovery.PROJECT_ROOT = Path("/tmp/Space Path/Project")

    def tearDown(self):
        self.patcher.stop()
        self.run_discovery.PROJECT_ROOT = self.original_root

        self.modules_patcher.stop()
        if 'execution.run_discovery' in sys.modules:
            del sys.modules['execution.run_discovery']

    def test_run_stage_secure_execution(self):
        """
        Verify that run_stage uses shell=False (list args) and handles spaces in path.
        """
        config_path = "/tmp/Space Path/config.json"
        script = "myscript.py"
        description = "Test Stage"

        self.run_discovery.run_stage(config_path, script, description)

        args, kwargs = self.mock_run.call_args

        # Verify shell is NOT True
        self.assertFalse(kwargs.get('shell'), "Should NOT be using shell=True")

        # Verify command is a list
        cmd = args[0]
        self.assertIsInstance(cmd, list)

        # Verify arguments are preserved correctly even with spaces
        expected_cmd = [
            sys.executable,
            f"DiscoveryEngine/{script}",
            "--config",
            str(config_path),
        ]
        self.assertEqual(cmd, expected_cmd)

    @patch('pathlib.Path.exists')
    def test_convert_to_strategy_factory_secure_execution(self, mock_exists):
        mock_exists.return_value = True
        self.run_discovery.convert_to_strategy_factory("crypto", "H1")

        args, kwargs = self.mock_run.call_args

        self.assertFalse(kwargs.get('shell'), "Should NOT be using shell=True")
        cmd = args[0]
        self.assertIsInstance(cmd, list)

        # Reconstruct expected paths to assert the exact command list
        category = "crypto"
        timeframe = "H1"
        # The tested function uses the patched PROJECT_ROOT
        expected_input_file = self.run_discovery.PROJECT_ROOT / "DiscoveryEngine" / "database" / f"volume_analysis_{category}_{timeframe}.json"
        expected_output_file = self.run_discovery.PROJECT_ROOT / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"

        expected_cmd = [
            sys.executable,
            "execution/convert_discovery_to_strategies.py",
            "--timeframe", timeframe,
            "--source", "stage4",
            "--input", str(expected_input_file),
            "--output", str(expected_output_file),
        ]
        self.assertEqual(cmd, expected_cmd)

    @patch('pathlib.Path.exists')
    def test_run_strategy_factory_secure_execution(self, mock_exists):
        mock_exists.return_value = True
        self.run_discovery.run_strategy_factory("crypto", "H1")

        args, kwargs = self.mock_run.call_args

        self.assertFalse(kwargs.get('shell'), "Should NOT be using shell=True")
        cmd = args[0]
        self.assertIsInstance(cmd, list)

        # Reconstruct expected paths to assert the exact command list
        category = "crypto"
        timeframe = "H1"
        # The tested function uses the patched PROJECT_ROOT
        expected_candidates_file = self.run_discovery.PROJECT_ROOT / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"
        expected_output_file = self.run_discovery.PROJECT_ROOT / "StrategyFactory" / "reports" / f"backtest_results_{category}_{timeframe}.json"

        expected_cmd = [
            sys.executable,
            "StrategyFactory/run_batch_backtest.py",
            "--timeframe", timeframe,
            "--candidates", str(expected_candidates_file),
            "--output", str(expected_output_file),
        ]
        self.assertEqual(cmd, expected_cmd)

if __name__ == '__main__':
    unittest.main()
