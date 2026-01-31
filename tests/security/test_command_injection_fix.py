import sys
import pytest
from unittest.mock import MagicMock, patch

@pytest.fixture
def run_discovery_module():
    """
    Fixture to safely import execution.run_discovery with mocked dependencies,
    without polluting sys.modules for other tests.
    """
    health_check_mock = MagicMock()

    mocks = {
        "MetaTrader5": MagicMock(),
        "DiscoveryEngine.bridge.mt5_client": MagicMock(),
        "DiscoveryEngine": MagicMock(),
        "DiscoveryEngine.health_check": health_check_mock,
        "pandas": MagicMock(), # Added pandas mock
    }

    # We patch sys.modules to inject our mocks
    with patch.dict(sys.modules, mocks):
        # Ensure we don't use a cached version of the module
        if 'execution.run_discovery' in sys.modules:
            del sys.modules['execution.run_discovery']

        import execution.run_discovery
        yield execution.run_discovery

        # Cleanup
        if 'execution.run_discovery' in sys.modules:
            del sys.modules['execution.run_discovery']

def test_run_stage_uses_list_args(run_discovery_module):
    """Verify run_stage uses subprocess.run with a list of arguments and shell=False"""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0

        # Call the function
        run_discovery_module.run_stage("config.json", "script.py", "Test Stage")

        # Verify call
        assert mock_run.called
        args, kwargs = mock_run.call_args
        cmd = args[0]

        if kwargs.get("shell") is True:
            pytest.fail("subprocess.run called with shell=True")

        assert isinstance(cmd, list), "Command should be a list"
        # Check components
        assert cmd[0] == sys.executable
        assert "DiscoveryEngine/script.py" in str(cmd[1])
        assert "--config" in cmd
        assert "config.json" in cmd

def test_convert_to_strategy_factory_uses_list_args(run_discovery_module):
    """Verify convert_to_strategy_factory uses list args"""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0

        # Mock file existence checks
        with patch("pathlib.Path.exists", return_value=True):
            run_discovery_module.convert_to_strategy_factory("test", "H1")

        assert mock_run.called
        args, kwargs = mock_run.call_args
        cmd = args[0]

        if kwargs.get("shell") is True:
            pytest.fail("subprocess.run called with shell=True")

        assert isinstance(cmd, list)
        assert cmd[0] == sys.executable
        assert cmd[1] == "execution/convert_discovery_to_strategies.py"

def test_run_strategy_factory_uses_list_args(run_discovery_module):
    """Verify run_strategy_factory uses list args"""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0

        with patch("pathlib.Path.exists", return_value=True):
            run_discovery_module.run_strategy_factory("test", "H1")

        assert mock_run.called
        args, kwargs = mock_run.call_args
        cmd = args[0]

        if kwargs.get("shell") is True:
            pytest.fail("subprocess.run called with shell=True")

        assert isinstance(cmd, list)
        assert cmd[0] == sys.executable
        assert "StrategyFactory/run_batch_backtest.py" in str(cmd[1])
