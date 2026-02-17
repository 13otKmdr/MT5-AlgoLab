import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
from pathlib import Path
import os
import sys

# Set environment variable to limit concurrent runs for testing
os.environ["MAX_CONCURRENT_DISCOVERY_RUNS"] = "2"

print("Importing DiscoveryRunner...")
try:
    from web.services.discovery_runner import DiscoveryRunner, RunStatus
    print("DiscoveryRunner imported.")
except ImportError as e:
    print(f"Failed to import: {e}")
    sys.exit(1)

async def test_concurrent_runs_limit():
    """
    Test that DiscoveryRunner limits the number of concurrent runs.
    """
    print("Starting test_concurrent_runs_limit")
    runner = DiscoveryRunner()

    # Mock the discovery script existence check
    with patch("pathlib.Path.exists", return_value=True):

        # Mock subprocess execution to simulate a running process
        async def mock_subprocess(*args, **kwargs):
            print("Mock subprocess starting...")
            process = AsyncMock()
            process.returncode = 0
            # Simulating a long running process
            async def wait_impl():
                print("Mock subprocess waiting...")
                await asyncio.sleep(0.1) # Faster sleep
                print("Mock subprocess finished waiting.")
                return 0
            process.wait = AsyncMock(side_effect=wait_impl)
            process.stdout = AsyncMock()
            process.stdout.readline = AsyncMock(return_value=b"")
            process.stderr = AsyncMock()
            process.stderr.readline = AsyncMock(return_value=b"")
            return process

        with patch("asyncio.create_subprocess_exec", side_effect=mock_subprocess) as mock_exec:

            # Start 1st run
            print("Launching run 1")
            run1_id = await runner.start_discovery(category="test1")
            print(f"Run 1 launched: {run1_id}")

            # Start 2nd run
            print("Launching run 2")
            run2_id = await runner.start_discovery(category="test2")
            print(f"Run 2 launched: {run2_id}")

            # Start 3rd run - SHOULD FAIL if limit is 2
            print("Launching run 3")
            try:
                await runner.start_discovery(category="test3")
                print("Run 3 launched (UNEXPECTED)")
                # If this passes, it means the fix is NOT implemented yet, which is expected for reproduction.
            except Exception as e:
                print(f"Run 3 failed: {e}")
                if "concurrent" in str(e).lower() or "limit" in str(e).lower():
                    print("Test Passed: Limit enforced")
                else:
                    print(f"Test Failed: Unexpected error {e}")
                return

            print("Test Failed: Limit NOT enforced")

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(test_concurrent_runs_limit())
