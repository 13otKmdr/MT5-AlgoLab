
import unittest
from unittest.mock import MagicMock, patch, AsyncMock
import asyncio
from web.services.discovery_runner import DiscoveryRunner, RunStatus, DiscoveryRun

class TestDiscoveryRunnerHardening(unittest.TestCase):

    def setUp(self):
        # Patch active_runs and progress_monitor to avoid side effects
        self.runner = DiscoveryRunner()
        self.runner.progress_monitor = MagicMock()
        self.runner.active_runs = {}
        # Mock _run_subprocess to avoid real execution
        self.runner._run_subprocess = AsyncMock()

    async def run_async(self, coro):
        return await coro

    def test_input_validation_symbol(self):
        """Test that start_discovery rejects invalid symbols."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Valid symbol
        try:
            loop.run_until_complete(self.runner.start_discovery(symbol="BTCF26.sim", timeframe="H1"))
        except Exception as e:
            self.fail(f"Valid symbol raised exception: {e}")

        # Invalid symbols (injection attempts)
        invalid_symbols = [
            "; rm -rf /",
            "../etc/passwd",
            "| whoami",
            "BTCF26 & echo 1",
            "Invalid Symbol With Spaces",
            "-flag"
        ]

        for sym in invalid_symbols:
            with self.assertRaises(ValueError, msg=f"Should reject symbol: {sym}"):
                loop.run_until_complete(self.runner.start_discovery(symbol=sym, timeframe="H1"))

        loop.close()

    def test_input_validation_category(self):
        """Test that start_discovery rejects invalid categories."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Valid category
        try:
            loop.run_until_complete(self.runner.start_discovery(category="crypto", timeframe="H1"))
        except Exception as e:
            self.fail(f"Valid category raised exception: {e}")

        # Invalid category
        with self.assertRaises(ValueError):
            loop.run_until_complete(self.runner.start_discovery(category="invalid_cat", timeframe="H1"))

        loop.close()

    def test_input_validation_timeframe(self):
        """Test that start_discovery rejects invalid timeframes."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Valid timeframe
        try:
            loop.run_until_complete(self.runner.start_discovery(category="crypto", timeframe="H1"))
        except Exception as e:
            self.fail(f"Valid timeframe raised exception: {e}")

        # Invalid timeframe
        with self.assertRaises(ValueError):
            loop.run_until_complete(self.runner.start_discovery(category="crypto", timeframe="INVALID_TF"))

        loop.close()

    def test_memory_limits(self):
        """Test that DiscoveryRun uses reduced memory limits."""
        run = DiscoveryRun(run_id="test")

        # Check maxlen of logs
        self.assertLessEqual(run.stdout_lines.maxlen, 2000, "stdout_lines maxlen too high (DoS risk)")
        self.assertLessEqual(run.stderr_lines.maxlen, 2000, "stderr_lines maxlen too high (DoS risk)")

    def test_cleanup_defaults(self):
        """Test that cleanup_completed keeps fewer runs by default."""
        # Mock cleanup_completed just to inspect signature or verify logic
        # But we can verify the default arg by inspecting the method signature
        import inspect
        sig = inspect.signature(self.runner.cleanup_completed)
        default_keep = sig.parameters['keep_last'].default
        self.assertLessEqual(default_keep, 5, "Default keep_last too high (DoS risk)")

if __name__ == "__main__":
    unittest.main()
