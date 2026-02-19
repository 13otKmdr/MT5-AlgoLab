import sys
import unittest
import asyncio
import os
from unittest.mock import MagicMock, patch, AsyncMock
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

class TestDiscoveryRunnerConcurrency(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Patch dependencies
        self.progress_monitor_patcher = patch('web.services.discovery_runner.ProgressMonitor')
        self.mock_progress_monitor_cls = self.progress_monitor_patcher.start()
        self.mock_progress_monitor = self.mock_progress_monitor_cls.return_value

        self.path_exists_patcher = patch('pathlib.Path.exists', return_value=True)
        self.path_exists_patcher.start()

        from web.services.discovery_runner import DiscoveryRunner, RunStatus
        self.DiscoveryRunner = DiscoveryRunner
        self.RunStatus = RunStatus

        self.runner = self.DiscoveryRunner(project_root=Path("/tmp"))
        self.running_event = asyncio.Event()

    async def asyncTearDown(self):
        # Signal all mocked processes to finish
        self.running_event.set()

        # Give a moment for tasks to complete
        await asyncio.sleep(0.1)

        self.progress_monitor_patcher.stop()
        self.path_exists_patcher.stop()

    async def test_max_concurrent_runs(self):
        """Test that DiscoveryRunner limits concurrent runs."""

        async def mock_wait():
            await self.running_event.wait()
            return 0

        # We need a proper AsyncMock that behaves like a subprocess object
        def create_mock_process(*args, **kwargs):
            p = AsyncMock()
            p.wait.side_effect = mock_wait
            p.stdout = AsyncMock()
            # simulate empty output immediately so capture tasks finish
            p.stdout.readline.return_value = b""
            p.stderr = AsyncMock()
            p.stderr.readline.return_value = b""
            return p

        with patch('asyncio.create_subprocess_exec', side_effect=create_mock_process) as mock_exec:
            # Launch 3 runs (assuming default limit is 3)
            for i in range(3):
                await self.runner.start_discovery(category="test", timeframe="H1")

            # Yield to let tasks reach wait state
            await asyncio.sleep(0.1)

            # Check active runs
            running = [r for r in self.runner.active_runs.values() if r.status == self.RunStatus.RUNNING]
            self.assertEqual(len(running), 3, f"Expected 3 running tasks, found {len(running)}")

            # Try 4th run - Should raise MaxConcurrentRunsError
            # We import the exception class dynamically as it might not be available at top level
            from web.services.discovery_runner import MaxConcurrentRunsError

            with self.assertRaises(MaxConcurrentRunsError):
                await self.runner.start_discovery(category="test", timeframe="H1")

if __name__ == '__main__':
    unittest.main()
