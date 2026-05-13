"""
Discovery Runner Service

Manages subprocess execution of discovery runs.
Handles process lifecycle, output capture, and status tracking.

Pattern based on: execution/run_discovery.py
"""

import asyncio
import logging
import uuid
import os
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, Optional, List, Deque
from collections import deque
from dataclasses import dataclass, field

from web.services.progress_monitor import ProgressMonitor

logger = logging.getLogger("DiscoveryRunner")


class RunStatus(str, Enum):
    """Status of a discovery run."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class DiscoveryRun:
    """
    Represents a single discovery run.

    Tracks subprocess, output, and metadata for a discovery execution.
    """
    run_id: str
    category: Optional[str] = None
    symbol: Optional[str] = None
    timeframe: str = "H1"
    run_backtest: bool = False
    status: RunStatus = RunStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    process: Optional[asyncio.subprocess.Process] = None
    # Limit log lines to prevent memory exhaustion (DoS mitigation)
    stdout_lines: Deque[str] = field(default_factory=lambda: deque(maxlen=2000))
    stderr_lines: Deque[str] = field(default_factory=lambda: deque(maxlen=2000))
    exit_code: Optional[int] = None
    error_message: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert run to dictionary for API responses."""
        return {
            "run_id": self.run_id,
            "category": self.category,
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "run_backtest": self.run_backtest,
            "status": self.status.value,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "exit_code": self.exit_code,
            "error_message": self.error_message,
            "stdout_lines": len(self.stdout_lines),
            "stderr_lines": len(self.stderr_lines),
        }


class DiscoveryRunner:
    """
    Service to manage discovery subprocess execution.

    Provides:
    - Launch discovery runs as background subprocesses
    - Track multiple concurrent runs
    - Capture and stream output
    - Query run status and results

    Usage:
        runner = DiscoveryRunner()
        run_id = await runner.start_discovery(category="crypto", timeframe="H1")
        status = runner.get_status(run_id)
        output = runner.get_output(run_id)
    """

    MAX_LINE_LENGTH = 4096
    MAX_LOG_LINES = 2000
    MAX_COMPLETED_RUNS = 5

    VALID_CATEGORIES = {
        'test', 'crypto', 'commodities', 'indices',
        'spot_fx_tier1', 'spot_fx_tier2',
        'spot_fx_tier3', 'spot_fx_tier4'
    }

    VALID_TIMEFRAMES = {
        "M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1", "MN1"
    }

    # Allow alphanumeric, dot, underscore, hyphen. Must start with alphanumeric.
    SYMBOL_PATTERN = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')

    def __init__(self, project_root: Optional[Path] = None):
        """
        Initialize discovery runner.

        Args:
            project_root: Path to project root. Defaults to 4 levels up from this file.
        """
        if project_root is None:
            # Default: web/services/discovery_runner.py -> 3 levels up to project root
            project_root = Path(__file__).parent.parent.parent

        self.project_root = project_root
        self.discovery_script = project_root / "execution" / "run_discovery.py"
        self.active_runs: Dict[str, DiscoveryRun] = {}
        self.progress_monitor = ProgressMonitor()

        # Validate discovery script exists
        if not self.discovery_script.exists():
            logger.warning(
                f"Discovery script not found at {self.discovery_script}. "
                "Ensure execution/run_discovery.py exists."
            )

    async def start_discovery(
        self,
        category: Optional[str] = None,
        symbol: Optional[str] = None,
        timeframe: str = "H1",
        run_backtest: bool = False,
    ) -> str:
        """
        Launch a new discovery run as a subprocess.

        Args:
            category: Discovery category (crypto, commodities, indices, etc.)
            symbol: Single symbol to analyze (alternative to category)
            timeframe: Timeframe for analysis (H1, H4, D1, etc.)
            run_backtest: Whether to run Strategy Factory backtest after discovery

        Returns:
            run_id: Unique identifier for this run

        Raises:
            ValueError: If neither category nor symbol is provided, or if inputs are invalid.
            FileNotFoundError: If discovery script doesn't exist
        """
        # Validation
        if not category and not symbol:
            raise ValueError("Must provide either category or symbol")

        # Security: Input validation
        if category and category not in self.VALID_CATEGORIES:
             raise ValueError(f"Invalid category: {category}")

        if symbol:
            if not self.SYMBOL_PATTERN.match(symbol):
                raise ValueError(f"Invalid symbol format: {symbol}")
            if '..' in symbol or '/' in symbol or '\\' in symbol:
                raise ValueError("Symbol contains invalid path characters")

        if timeframe not in self.VALID_TIMEFRAMES:
            raise ValueError(f"Invalid timeframe: {timeframe}")

        if not self.discovery_script.exists():
            raise FileNotFoundError(
                f"Discovery script not found: {self.discovery_script}"
            )

        # Clean up old completed runs first
        self.cleanup_completed()

        # Check concurrency limit
        active_count = sum(1 for run in self.active_runs.values()
                          if run.status in (RunStatus.PENDING, RunStatus.RUNNING))

        max_concurrent = int(os.getenv("MAX_CONCURRENT_DISCOVERY_RUNS", "3"))

        if active_count >= max_concurrent:
            raise RuntimeError(
                f"Maximum concurrent discovery runs ({max_concurrent}) reached. "
                "Please wait for a run to complete."
            )

        # Generate unique run ID
        run_id = str(uuid.uuid4())

        # Create run object
        run = DiscoveryRun(
            run_id=run_id,
            category=category,
            symbol=symbol,
            timeframe=timeframe,
            run_backtest=run_backtest,
            status=RunStatus.PENDING,
            # Explicitly set maxlen for logs from class constant
            stdout_lines=deque(maxlen=self.MAX_LOG_LINES),
            stderr_lines=deque(maxlen=self.MAX_LOG_LINES)
        )

        # Store run
        self.active_runs[run_id] = run

        # Initialize progress monitoring
        self.progress_monitor.initialize_run(
            run_id=run_id,
            category=category,
            timeframe=timeframe,
            symbols=None  # Will be detected from output
        )

        # Build command
        cmd = self._build_command(category, symbol, timeframe, run_backtest)

        # Launch subprocess in background
        asyncio.create_task(self._run_subprocess(run_id, cmd))

        logger.info(f"Launched discovery run {run_id}: {' '.join(cmd)}")

        return run_id

    def _build_command(
        self,
        category: Optional[str],
        symbol: Optional[str],
        timeframe: str,
        run_backtest: bool,
    ) -> List[str]:
        """
        Build command line arguments for run_discovery.py.

        Args:
            category: Discovery category
            symbol: Single symbol
            timeframe: Timeframe
            run_backtest: Whether to run backtest

        Returns:
            List of command arguments
        """
        cmd = ["python", str(self.discovery_script)]

        if category:
            cmd.extend(["--category", category])
        elif symbol:
            cmd.extend(["--symbol", symbol])

        cmd.extend(["--timeframe", timeframe])

        if run_backtest:
            cmd.append("--run-backtest")

        return cmd

    async def _run_subprocess(self, run_id: str, cmd: List[str]) -> None:
        """
        Execute discovery subprocess and capture output.

        Args:
            run_id: Unique run identifier
            cmd: Command to execute
        """
        run = self.active_runs.get(run_id)
        if not run:
            logger.error(f"Run {run_id} not found in active runs")
            return

        try:
            # Update status
            run.status = RunStatus.RUNNING
            run.start_time = datetime.utcnow()

            # Launch subprocess
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.project_root),
            )

            run.process = process

            # Capture output concurrently
            await asyncio.gather(
                self._capture_stdout(run_id, process.stdout),
                self._capture_stderr(run_id, process.stderr),
            )

            # Wait for process to complete
            exit_code = await process.wait()

            # Update final status
            run.exit_code = exit_code
            run.end_time = datetime.utcnow()

            if exit_code == 0:
                run.status = RunStatus.COMPLETED
                self.progress_monitor.complete_run(run_id, success=True)
                logger.info(f"Discovery run {run_id} completed successfully")
            else:
                run.status = RunStatus.FAILED
                run.error_message = f"Process exited with code {exit_code}"
                self.progress_monitor.complete_run(run_id, success=False)
                logger.error(f"Discovery run {run_id} failed with exit code {exit_code}")

        except Exception as e:
            # Handle errors
            run.status = RunStatus.FAILED
            run.end_time = datetime.utcnow()
            run.error_message = "An internal error occurred during the discovery run."
            self.progress_monitor.complete_run(run_id, success=False)
            logger.error(f"Discovery run {run_id} failed with exception: {e}", exc_info=True)

    async def _capture_stdout(self, run_id: str, stdout) -> None:
        """
        Capture stdout from subprocess and parse for progress updates.

        Args:
            run_id: Unique run identifier
            stdout: Subprocess stdout stream
        """
        run = self.active_runs.get(run_id)
        if not run:
            return

        try:
            while True:
                line = await stdout.readline()
                if not line:
                    break

                decoded = line.decode('utf-8').rstrip()

                # Truncate overly long lines to prevent memory exhaustion
                if len(decoded) > self.MAX_LINE_LENGTH:
                    decoded = decoded[:self.MAX_LINE_LENGTH] + " ... [TRUNCATED]"

                run.stdout_lines.append(decoded)
                logger.debug(f"[{run_id}] STDOUT: {decoded}")

                # Parse output for progress updates
                self.progress_monitor.parse_output(run_id, decoded)

        except Exception as e:
            logger.error(f"Error capturing stdout for {run_id}: {e}")

    async def _capture_stderr(self, run_id: str, stderr) -> None:
        """
        Capture stderr from subprocess and parse for progress updates.

        Args:
            run_id: Unique run identifier
            stderr: Subprocess stderr stream
        """
        run = self.active_runs.get(run_id)
        if not run:
            return

        try:
            while True:
                line = await stderr.readline()
                if not line:
                    break

                decoded = line.decode('utf-8').rstrip()

                # Truncate overly long lines to prevent memory exhaustion
                if len(decoded) > self.MAX_LINE_LENGTH:
                    decoded = decoded[:self.MAX_LINE_LENGTH] + " ... [TRUNCATED]"

                run.stderr_lines.append(decoded)
                logger.warning(f"[{run_id}] STDERR: {decoded}")

                # Parse output for progress updates
                self.progress_monitor.parse_output(run_id, decoded)

        except Exception as e:
            logger.error(f"Error capturing stderr for {run_id}: {e}")

    def get_status(self, run_id: str) -> Optional[Dict]:
        """
        Get status of a discovery run.

        Args:
            run_id: Unique run identifier

        Returns:
            Dictionary with run status, or None if not found
        """
        run = self.active_runs.get(run_id)
        if not run:
            return None

        return run.to_dict()

    def get_output(self, run_id: str, last_n: Optional[int] = None) -> Optional[Dict]:
        """
        Get output from a discovery run.

        Args:
            run_id: Unique run identifier
            last_n: Return only last N lines (None = all lines)

        Returns:
            Dictionary with stdout and stderr, or None if not found
        """
        run = self.active_runs.get(run_id)
        if not run:
            return None

        # Convert deque to list for slicing/response
        stdout = list(run.stdout_lines)
        stderr = list(run.stderr_lines)

        if last_n is not None:
            stdout = stdout[-last_n:]
            stderr = stderr[-last_n:]

        return {
            "run_id": run_id,
            "stdout": stdout,
            "stderr": stderr,
            "total_stdout_lines": len(run.stdout_lines),
            "total_stderr_lines": len(run.stderr_lines),
        }

    def get_progress(self, run_id: str) -> Optional[Dict]:
        """
        Get current progress update for a discovery run.

        Args:
            run_id: Unique run identifier

        Returns:
            Dictionary with progress details, or None if not found
        """
        update = self.progress_monitor.get_progress_update(run_id)
        if update:
            return update.to_dict()
        return None

    def list_runs(self, status: Optional[RunStatus] = None) -> List[Dict]:
        """
        List all discovery runs, optionally filtered by status.

        Args:
            status: Filter by status (None = all runs)

        Returns:
            List of run dictionaries
        """
        runs = self.active_runs.values()

        if status:
            runs = [r for r in runs if r.status == status]

        return [r.to_dict() for r in runs]

    async def cancel_run(self, run_id: str) -> bool:
        """
        Cancel a running discovery.

        Args:
            run_id: Unique run identifier

        Returns:
            True if cancelled, False if not found or not running
        """
        run = self.active_runs.get(run_id)
        if not run:
            return False

        if run.status != RunStatus.RUNNING or not run.process:
            return False

        try:
            # Terminate process
            run.process.terminate()

            # Wait briefly for graceful shutdown
            try:
                await asyncio.wait_for(run.process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                # Force kill if still running
                run.process.kill()
                await run.process.wait()

            # Update status
            run.status = RunStatus.CANCELLED
            run.end_time = datetime.utcnow()

            # Notify progress monitor
            self.progress_monitor.complete_run(run_id, success=False)

            logger.info(f"Cancelled discovery run {run_id}")
            return True

        except Exception as e:
            logger.error(f"Error cancelling run {run_id}: {e}")
            return False

    def cleanup_completed(self, keep_last: int = MAX_COMPLETED_RUNS) -> int:
        """
        Remove old completed/failed runs from memory.

        Args:
            keep_last: Number of most recent runs to keep (default: MAX_COMPLETED_RUNS=5)

        Returns:
            Number of runs removed
        """
        # Get completed/failed runs sorted by end time
        finished_runs = [
            (run_id, run)
            for run_id, run in self.active_runs.items()
            if run.status in (RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED)
            and run.end_time is not None
        ]

        finished_runs.sort(key=lambda x: x[1].end_time, reverse=True)

        # Remove old runs beyond keep_last
        to_remove = finished_runs[keep_last:]

        for run_id, _ in to_remove:
            # Clean up progress monitor
            self.progress_monitor.cleanup_run(run_id)
            # Remove from active runs
            del self.active_runs[run_id]

        removed_count = len(to_remove)
        if removed_count > 0:
            logger.info(f"Cleaned up {removed_count} old discovery runs")

        return removed_count
