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

class TestDiscoveryRunnerMemory(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.runner = DiscoveryRunner(project_root=PROJECT_ROOT)
        self.runner.discovery_script = MagicMock()
        self.runner.discovery_script.exists.return_value = True

        # Patch cleanup_completed to do nothing
        self.runner.cleanup_completed = MagicMock()

    async def test_memory_limit(self):
        """Test that stdout_lines grows unbounded (reproduction) or is capped (fix)."""

        # Mock subprocess creation
        with patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as mock_exec:
            # Setup mock process
            mock_process = MagicMock()
            mock_process.wait = AsyncMock(return_value=0)
            mock_process.stdout = AsyncMock()
            mock_process.stderr = AsyncMock()

            # Generate 25,000 lines for stdout
            lines = [f"Line {i}\n".encode() for i in range(25000)]
            lines.append(b'') # End of stream

            # Use side_effect for readline to return items from iterator
            mock_process.stdout.readline.side_effect = lines
            mock_process.stderr.readline.return_value = b'' # No stderr

            mock_exec.return_value = mock_process

            # Start run
            run_id = await self.runner.start_discovery(category="test_memory")

            # Wait for run to complete
            for _ in range(50):
                await asyncio.sleep(0.1)
                status = self.runner.get_status(run_id)
                if status and status['status'] == 'completed':
                    break

            status = self.runner.get_status(run_id)
            self.assertEqual(status['status'], 'completed')

            # Check stdout_lines count
            stdout_count = status['stdout_lines']
            print(f"Stdout lines count: {stdout_count}")

            # Assert capped growth (fix)
            # Should be capped at 20000
            self.assertEqual(stdout_count, 20000)

            # Verify content is the tail
            output = self.runner.get_output(run_id)
            self.assertEqual(len(output['stdout']), 20000)
            self.assertEqual(output['stdout'][-1], "Line 24999")
            self.assertEqual(output['stdout'][0], "Line 5000") # 25000 - 20000 = 5000

if __name__ == '__main__':
    unittest.main()
