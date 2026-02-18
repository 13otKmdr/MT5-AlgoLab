
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
import sys
import os

# Ensure web module is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from web.services.discovery_runner import DiscoveryRunner, RunStatus

# Define the exception locally for the test until it's implemented in the module
try:
    from web.services.discovery_runner import MaxConcurrentRunsError
except ImportError:
    class MaxConcurrentRunsError(Exception):
        pass

async def test_concurrency_limit_enforced():
    """
    Test that the discovery runner enforces the maximum concurrent runs limit.
    """
    print("Starting concurrency limit test...")

    # Mock the discovery script path to exist
    with patch('pathlib.Path.exists', return_value=True):
        # Patch env var
        with patch.dict(os.environ, {"MAX_CONCURRENT_DISCOVERY_RUNS": "3"}):
            runner = DiscoveryRunner()

            # Mock _run_subprocess to do nothing so runs stay PENDING/RUNNING
            with patch.object(DiscoveryRunner, '_run_subprocess', new_callable=AsyncMock) as mock_run_subprocess:

                # Start 3 runs (should succeed)
                print("Starting 3 runs...")
                for i in range(3):
                    run_id = await runner.start_discovery(category=f"test_{i}")
                    print(f"Started run {i}: {run_id}")

                # Verify 3 runs are active
                active_runs = [r for r in runner.active_runs.values()
                              if r.status in (RunStatus.PENDING, RunStatus.RUNNING)]
                print(f"Active runs: {len(active_runs)}")
                assert len(active_runs) == 3

                # Try to start a 4th run (should fail)
                print("Attempting to start 4th run (expecting failure)...")
                try:
                    await runner.start_discovery(category="test_overflow")
                    # If we reach here, the limit was NOT enforced
                    print("Run started successfully (unexpectedly).")
                    raise AssertionError("VULNERABILITY CONFIRMED: MaxConcurrentRunsError was not raised")
                except Exception as e:
                    # Check if it's the expected error
                    if "MaxConcurrentRunsError" in type(e).__name__:
                        print("SUCCESS: MaxConcurrentRunsError was raised as expected.")
                    elif isinstance(e, AssertionError) and "VULNERABILITY CONFIRMED" in str(e):
                        # This is our own assertion, re-raise it
                        raise e
                    else:
                        print(f"Caught unexpected exception: {type(e).__name__}: {e}")
                        raise e

if __name__ == "__main__":
    try:
        asyncio.run(test_concurrency_limit_enforced())
        print("Test passed!")
    except AssertionError as e:
        print(f"Test failed as expected (reproduction): {e}")
        # Exit with success code because failure confirms the issue
        sys.exit(0)
    except Exception as e:
        print(f"Test failed with unexpected error: {e}")
        sys.exit(1)
