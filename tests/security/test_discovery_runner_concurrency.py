import sys
import unittest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
import os

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

class TestDiscoveryRunnerConcurrency(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Patch dependencies before importing DiscoveryRunner
        self.modules_patcher = patch.dict(sys.modules, {
            'numpy': MagicMock(),
            'pandas': MagicMock(),
            'MetaTrader5': MagicMock(),
            'DiscoveryEngine': MagicMock(),
        })
        self.modules_patcher.start()

        # Import the module under test dynamically to apply patches
        from web.services import discovery_runner
        self.module = discovery_runner

        # Patch subprocess.run to avoid actual execution
        self.subprocess_patcher = patch('asyncio.create_subprocess_exec')
        self.mock_subprocess = self.subprocess_patcher.start()

        # Mock process object
        self.mock_process = MagicMock()

        # specific async mocks for readline
        async def mock_stdout_readline():
            return b''  # Return EOF immediately to avoid infinite loops in _capture_stdout

        async def mock_stderr_readline():
            return b''

        self.mock_process.stdout.readline = MagicMock(side_effect=mock_stdout_readline)
        self.mock_process.stderr.readline = MagicMock(side_effect=mock_stderr_readline)

        # wait is async
        self.mock_process.wait = AsyncMock(return_value=0)

        self.mock_subprocess.return_value = self.mock_process

        # Patch Path.exists to return True
        self.path_patcher = patch('pathlib.Path.exists', return_value=True)
        self.path_patcher.start()

    async def asyncTearDown(self):
        self.modules_patcher.stop()
        self.subprocess_patcher.stop()
        self.path_patcher.stop()

    async def test_concurrency_limit_enforced(self):
        """Test that DiscoveryRunner enforces a maximum number of concurrent runs."""
        # Use the imported module from setUp
        DiscoveryRunner = self.module.DiscoveryRunner
        RunStatus = self.module.RunStatus
        MaxConcurrentRunsError = self.module.MaxConcurrentRunsError

        runner = DiscoveryRunner()

        # Mock MAX_CONCURRENT_DISCOVERY_RUNS = 3
        with patch.object(self.module, 'MAX_CONCURRENT_DISCOVERY_RUNS', 3):

            # Start 3 runs - should succeed
            run_ids = []
            for i in range(3):
                # Since start_discovery is async, we await it
                run_id = await runner.start_discovery(category="test", timeframe="H1")
                run_ids.append(run_id)

                # Mock the process starting immediately to update status
                if run_id in runner.active_runs:
                    runner.active_runs[run_id].status = RunStatus.RUNNING

            # Verify 3 runs are active
            running_count = len([r for r in runner.active_runs.values() if r.status == RunStatus.RUNNING])
            self.assertEqual(running_count, 3, "Should have 3 running tasks")

            # Try to start 4th run - should fail with MaxConcurrentRunsError
            with self.assertRaises(MaxConcurrentRunsError):
                 await runner.start_discovery(category="test", timeframe="H1")

if __name__ == '__main__':
    unittest.main()
