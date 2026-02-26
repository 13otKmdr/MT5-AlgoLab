import sys
import asyncio
import unittest
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
import os

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Mock dependencies before import
try:
    import pandas
except ImportError:
    sys.modules['pandas'] = MagicMock()
try:
    import numpy
except ImportError:
    sys.modules['numpy'] = MagicMock()
try:
    import MetaTrader5
except ImportError:
    sys.modules['MetaTrader5'] = MagicMock()

from web.services.discovery_runner import DiscoveryRunner, RunStatus

class TestDiscoveryRunnerConcurrency(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.runner = DiscoveryRunner(project_root=PROJECT_ROOT)
        self.runner.discovery_script = MagicMock()
        self.runner.discovery_script.exists.return_value = True

        # Patch cleanup_completed to do nothing
        self.runner.cleanup_completed = MagicMock()

    async def test_concurrency_limit_enforcement(self):
        """Test that start_discovery enforces MAX_CONCURRENT_DISCOVERY_RUNS."""

        # Create an event to control when processes finish
        process_finish_event = asyncio.Event()

        # Mock subprocess creation
        with patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as mock_exec:
            # Setup mock process
            mock_process = MagicMock()

            async def mock_wait():
                await process_finish_event.wait()
                return 0

            mock_process.wait = AsyncMock(side_effect=mock_wait)

            mock_process.stdout = AsyncMock()
            mock_process.stdout.readline.return_value = b''

            mock_process.stderr = AsyncMock()
            mock_process.stderr.readline.return_value = b''

            mock_exec.return_value = mock_process

            # Set limit to 2
            with patch.dict(os.environ, {'MAX_CONCURRENT_DISCOVERY_RUNS': '2'}):

                # Start run 1
                await self.runner.start_discovery(category="test")

                # Start run 2
                await self.runner.start_discovery(category="crypto")

                # Verify we have 2 active runs
                active_count = sum(1 for run in self.runner.active_runs.values()
                                 if run.status in (RunStatus.PENDING, RunStatus.RUNNING))
                self.assertEqual(active_count, 2, "Should have 2 active runs")

                # Try to start run 3 - EXPECT FAILURE
                try:
                    await self.runner.start_discovery(category="test")
                    self.fail("Should have raised RuntimeError for exceeding concurrency limit")
                except RuntimeError as e:
                    self.assertIn("Maximum concurrent discovery runs", str(e))
                except Exception as e:
                    # Fail if unexpected exception
                    self.fail(f"Unexpected exception: {e}")
                finally:
                    # Clean up: allow processes to finish so test can exit cleanly
                    process_finish_event.set()

                    # Wait for tasks to complete? Not strictly necessary as IsolatedAsyncioTestCase handles pending tasks?
                    # But good practice.
                    # We can't easily wait for the tasks created inside start_discovery unless we track them.
                    # But the test framework should handle it.

if __name__ == '__main__':
    unittest.main()
