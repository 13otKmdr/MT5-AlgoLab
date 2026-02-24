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

class TestDiscoveryRunnerLineLength(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.runner = DiscoveryRunner(project_root=PROJECT_ROOT)
        self.runner.discovery_script = MagicMock()
        self.runner.discovery_script.exists.return_value = True

        # Patch cleanup_completed to do nothing
        self.runner.cleanup_completed = MagicMock()

    async def test_line_length_truncated(self):
        """Test that stdout_lines are truncated to prevent DoS."""

        # Mock subprocess creation
        with patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as mock_exec:
            # Setup mock process
            mock_process = MagicMock()
            mock_process.wait = AsyncMock(return_value=0)
            mock_process.stdout = AsyncMock()
            mock_process.stderr = AsyncMock()

            # Generate a very long line (10,000 chars)
            # The limit is 4096
            long_line = ("A" * 10000 + "\n").encode()
            lines = [long_line, b''] # End of stream

            # Use side_effect for readline to return items from iterator
            mock_process.stdout.readline.side_effect = lines
            mock_process.stderr.readline.return_value = b'' # No stderr

            mock_exec.return_value = mock_process

            # Start run
            run_id = await self.runner.start_discovery(category="test_length_truncation")

            # Wait for run to complete
            for _ in range(50):
                await asyncio.sleep(0.1)
                status = self.runner.get_status(run_id)
                if status and status['status'] == 'completed':
                    break

            status = self.runner.get_status(run_id)
            self.assertEqual(status['status'], 'completed')

            # Verify content is truncated
            output = self.runner.get_output(run_id)
            stdout_lines = output['stdout']
            self.assertEqual(len(stdout_lines), 1)

            # Expected length: 4096 + len("... [TRUNCATED]") = 4096 + 15 = 4111
            captured_line = stdout_lines[0]

            # Assert truncated
            self.assertTrue(captured_line.endswith("... [TRUNCATED]"))
            self.assertEqual(len(captured_line), 4096 + 15)
            self.assertTrue(captured_line.startswith("AAAAA"))

if __name__ == '__main__':
    unittest.main()
