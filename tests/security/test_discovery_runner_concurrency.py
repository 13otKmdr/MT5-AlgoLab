import sys
import asyncio
import unittest
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
import os

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from web.services.discovery_runner import DiscoveryRunner, RunStatus

class TestDiscoveryRunnerConcurrency(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.runner = DiscoveryRunner(project_root=PROJECT_ROOT)
        self.runner.discovery_script = MagicMock()
        self.runner.discovery_script.exists.return_value = True

    async def asyncTearDown(self):
        # Cancel any pending tasks created during tests
        for task in asyncio.all_tasks():
            if task is not asyncio.current_task():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

    async def test_concurrency_limit_enforcement(self):
        """Test that start_discovery enforces MAX_CONCURRENT_DISCOVERY_RUNS."""

        # Mock subprocess creation
        with patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as mock_exec:
            # Setup mock process that hangs
            mock_process = MagicMock()

            async def wait_forever():
                try:
                    await asyncio.sleep(60)
                except asyncio.CancelledError:
                    pass
                return 0

            mock_process.wait = AsyncMock(side_effect=wait_forever)
            mock_process.stdout = AsyncMock()
            mock_process.stdout.readline = AsyncMock(return_value=b"")
            mock_process.stderr = AsyncMock()
            mock_process.stderr.readline = AsyncMock(return_value=b"")

            mock_exec.return_value = mock_process

            # Set limit to 2 via env var
            with patch.dict(os.environ, {'MAX_CONCURRENT_DISCOVERY_RUNS': '2'}):

                # Start run 1
                await self.runner.start_discovery(category="test1")

                # Start run 2
                await self.runner.start_discovery(category="test2")

                # Try to start run 3 - EXPECT FAILURE
                # This will fail (test failure) if the limit is not implemented
                with self.assertRaises(RuntimeError, msg="Should have raised RuntimeError for exceeding concurrency limit"):
                     await self.runner.start_discovery(category="test3")

if __name__ == '__main__':
    unittest.main()
