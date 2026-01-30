import sys
import pytest
from unittest.mock import MagicMock, patch

# Mock MetaTrader5 and other modules before importing execution.run_discovery
sys.modules["MetaTrader5"] = MagicMock()
sys.modules["DiscoveryEngine.bridge.mt5_client"] = MagicMock()
# Also mock health_check to avoid the NameError bug during import if possible
# But run_discovery imports health_check directly
health_check_mock = MagicMock()
sys.modules["DiscoveryEngine.health_check"] = health_check_mock
# And DiscoveryEngine itself
sys.modules["DiscoveryEngine"] = MagicMock()
sys.modules["DiscoveryEngine"].health_check = health_check_mock

# Now we can import run_discovery
# We need to make sure PROJECT_ROOT is handled correctly or mocked
# run_discovery uses Path(__file__).parent.parent
from execution import run_discovery

# Cleanup DiscoveryEngine mock to prevent polluting other tests
if "DiscoveryEngine" in sys.modules:
    del sys.modules["DiscoveryEngine"]

def test_run_stage_uses_list_args():
    """Verify run_stage uses subprocess.run with a list of arguments and shell=False"""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0

        # Call the function
        run_discovery.run_stage("config.json", "script.py", "Test Stage")

        # Verify call
        assert mock_run.called
        args, kwargs = mock_run.call_args
        cmd = args[0]

        # If shell is True (the vulnerability), this assertion will fail
        # If shell is False (the fix), it should pass
        # But also cmd needs to be a list for shell=False

        if kwargs.get("shell") is True:
            pytest.fail("subprocess.run called with shell=True")

        assert isinstance(cmd, list), "Command should be a list"
        # Check components
        assert cmd[0] == sys.executable
        assert "DiscoveryEngine/script.py" in str(cmd[1])
        assert "--config" in cmd
        assert "config.json" in cmd

def test_convert_to_strategy_factory_uses_list_args():
    """Verify convert_to_strategy_factory uses list args"""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0

        # Mock file existence checks
        with patch("pathlib.Path.exists", return_value=True):
            run_discovery.convert_to_strategy_factory("test", "H1")

        assert mock_run.called
        args, kwargs = mock_run.call_args
        cmd = args[0]

        if kwargs.get("shell") is True:
            pytest.fail("subprocess.run called with shell=True")

        assert isinstance(cmd, list)
        assert cmd[0] == sys.executable
        assert cmd[1] == "execution/convert_discovery_to_strategies.py"

def test_run_strategy_factory_uses_list_args():
    """Verify run_strategy_factory uses list args"""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0

        with patch("pathlib.Path.exists", return_value=True):
            run_discovery.run_strategy_factory("test", "H1")

        assert mock_run.called
        args, kwargs = mock_run.call_args
        cmd = args[0]

        if kwargs.get("shell") is True:
            pytest.fail("subprocess.run called with shell=True")

        assert isinstance(cmd, list)
        assert cmd[0] == sys.executable
        assert "StrategyFactory/run_batch_backtest.py" in str(cmd[1])
