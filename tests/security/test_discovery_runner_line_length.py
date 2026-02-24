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
        # Mock discovery script to exist
        self.runner.discovery_script = MagicMock()
        self.runner.discovery_script.exists.return_value = True

        # Patch cleanup_completed
        self.runner.cleanup_completed = MagicMock()

    async def test_long_line_truncation(self):
        """Test that extremely long output lines are truncated."""

        # Mock subprocess creation
        with patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as mock_exec:
            # Setup mock process
            mock_process = MagicMock()
            mock_process.wait = AsyncMock(return_value=0)
            mock_process.stdout = AsyncMock()
            mock_process.stderr = AsyncMock()

            # Create a very long line (e.g. 10KB)
            long_line_content = "A" * 10000
            long_line = f"START{long_line_content}END\n".encode()

            # Setup stdout to return this long line
            mock_process.stdout.readline.side_effect = [long_line, b'']
            mock_process.stderr.readline.return_value = b''

            mock_exec.return_value = mock_process

            # Start run
            run_id = await self.runner.start_discovery(category="test_length")

            # Wait for completion
            for _ in range(50):
                await asyncio.sleep(0.1)
                status = self.runner.get_status(run_id)
                if status and status['status'] == 'completed':
                    break

            status = self.runner.get_status(run_id)
            self.assertEqual(status['status'], 'completed')

            # Check output
            output = self.runner.get_output(run_id)
            captured_line = output['stdout'][0]

            # Check if line was truncated
            # We expect a reasonable limit, say 4096 chars
            MAX_LENGTH = 4096

            print(f"Captured line length: {len(captured_line)}")

            if len(captured_line) > MAX_LENGTH + 100: # Allow some buffer for truncation marker
                self.fail(f"Line was not truncated! Length: {len(captured_line)}")

            # Check for truncation marker if we implement it
            if "TRUNCATED" not in captured_line and len(captured_line) < len(long_line_content):
                 self.fail("Line appears truncated but no marker found")

if __name__ == '__main__':
    unittest.main()
