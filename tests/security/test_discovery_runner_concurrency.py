import asyncio
import sys
import os
from unittest.mock import MagicMock, patch
import pytest

# Ensure web module can be found if running directly
if os.getcwd() not in sys.path:
    sys.path.insert(0, os.getcwd())

from web.services.discovery_runner import DiscoveryRunner, RunStatus, MaxConcurrentRunsError

@pytest.mark.asyncio
async def test_discovery_runner_concurrency_limit():
    """
    Verify that DiscoveryRunner enforces the maximum concurrent runs limit.

    This test mocks asyncio.create_subprocess_exec to simulate long-running processes
    and asserts that launching more than `max_concurrent_runs` raises MaxConcurrentRunsError.
    """

    # Create futures for wait() that we can control manually
    wait_futures = []

    async def create_process_mock(*args, **kwargs):
        process = MagicMock()

        # Create a future that we'll resolve later to simulate running process
        f = asyncio.Future()
        wait_futures.append(f)
        process.wait.return_value = f

        # Stdout/stderr end immediately (simulate no output or fast output)
        async def readline_mock():
            return b""

        process.stdout.readline.side_effect = readline_mock
        process.stderr.readline.side_effect = readline_mock

        return process

    # Patch create_subprocess_exec with our async mock
    with patch("asyncio.create_subprocess_exec", side_effect=create_process_mock):
        # Initialize with max_concurrent_runs=3
        runner = DiscoveryRunner(max_concurrent_runs=3)

        # Launch 3 runs (should succeed)
        for i in range(3):
            await runner.start_discovery(category=f"cat_{i}", timeframe="H1")

        # Give event loop a cycle to start tasks and update status
        await asyncio.sleep(0.01)

        # Check running count
        running = [r for r in runner.active_runs.values() if r.status in (RunStatus.PENDING, RunStatus.RUNNING)]
        assert len(running) == 3

        # Try to launch 4th run - should fail
        with pytest.raises(MaxConcurrentRunsError) as excinfo:
            await runner.start_discovery(category="cat_4", timeframe="H1")

        assert "Maximum number of concurrent discovery runs reached" in str(excinfo.value)

        # Cleanup: resolve futures so tasks can finish
        for f in wait_futures:
            if not f.done():
                f.set_result(0)

        # Allow cleanup to process
        await asyncio.sleep(0.01)

if __name__ == "__main__":
    # Allow running directly for verification
    try:
        asyncio.run(test_discovery_runner_concurrency_limit())
        print("Test passed!")
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
