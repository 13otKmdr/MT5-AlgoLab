"""
Progress Monitor Service

Tracks real-time progress of discovery runs by parsing subprocess output.
Maintains state about current stage, symbol, and completion percentage.

Pattern based on: execution/run_discovery.py
"""

import logging
import re
import threading
from datetime import datetime
from enum import Enum
from typing import Dict, Optional, List
from dataclasses import dataclass, field

logger = logging.getLogger("ProgressMonitor")


class DiscoveryStage(str, Enum):
    """Discovery pipeline stages."""
    INITIALIZING = "initializing"
    TRIGGER = "trigger"
    CONFIRMATION = "confirmation"
    BASELINE = "baseline"
    VOLUME = "volume"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class StageProgress:
    """
    Progress tracking for a single discovery stage.
    """
    stage: DiscoveryStage
    total_symbols: int = 0
    completed_symbols: int = 0
    current_symbol: Optional[str] = None
    total_indicators: int = 0
    completed_indicators: int = 0
    current_indicator: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    errors: List[str] = field(default_factory=list)

    @property
    def stage_progress_pct(self) -> float:
        """Calculate progress within current stage (0-100)."""
        if self.total_indicators == 0 or self.total_symbols == 0:
            return 0.0

        # Weight symbols and indicators equally
        symbol_weight = 0.5
        indicator_weight = 0.5

        symbol_progress = (self.completed_symbols / self.total_symbols) * symbol_weight
        indicator_progress = (self.completed_indicators / self.total_indicators) * indicator_weight

        return round((symbol_progress + indicator_progress) * 100, 2)


@dataclass
class ProgressUpdate:
    """
    Real-time progress update for WebSocket streaming.
    """
    run_id: str
    category: Optional[str]
    timeframe: str
    current_stage: DiscoveryStage
    overall_progress: float  # 0-100
    stage_progress: float  # 0-100
    current_symbol: Optional[str]
    current_indicator: Optional[str]
    timestamp: datetime
    message: str
    stage_details: Dict[DiscoveryStage, StageProgress] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert update to dictionary for JSON serialization."""
        return {
            "run_id": self.run_id,
            "category": self.category,
            "timeframe": self.timeframe,
            "current_stage": self.current_stage.value,
            "overall_progress": self.overall_progress,
            "stage_progress": self.stage_progress,
            "current_symbol": self.current_symbol,
            "current_indicator": self.current_indicator,
            "timestamp": self.timestamp.isoformat(),
            "message": self.message,
            "stage_details": {
                stage.value: {
                    "stage": stage.value,
                    "total_symbols": details.total_symbols,
                    "completed_symbols": details.completed_symbols,
                    "current_symbol": details.current_symbol,
                    "total_indicators": details.total_indicators,
                    "completed_indicators": details.completed_indicators,
                    "current_indicator": details.current_indicator,
                    "stage_progress_pct": details.stage_progress_pct,
                    "errors": details.errors,
                }
                for stage, details in self.stage_details.items()
            }
        }


class ProgressMonitor:
    """
    Service to track and report real-time progress of discovery runs.

    Parses subprocess output to extract progress information:
    - Detects stage transitions (trigger → confirmation → baseline → volume)
    - Tracks symbol and indicator processing
    - Calculates completion percentages
    - Generates progress updates for WebSocket streaming

    Usage:
        monitor = ProgressMonitor()
        monitor.initialize_run(run_id, category="crypto", timeframe="H1")

        # Parse output lines
        for line in output_lines:
            monitor.parse_output(run_id, line)

        # Get current progress
        update = monitor.get_progress_update(run_id)
    """

    # Stage order for overall progress calculation
    STAGE_ORDER = [
        DiscoveryStage.INITIALIZING,
        DiscoveryStage.TRIGGER,
        DiscoveryStage.CONFIRMATION,
        DiscoveryStage.BASELINE,
        DiscoveryStage.VOLUME,
        DiscoveryStage.COMPLETED,
    ]

    # Stage weight in overall progress
    STAGE_WEIGHTS = {
        DiscoveryStage.INITIALIZING: 0.05,
        DiscoveryStage.TRIGGER: 0.23,
        DiscoveryStage.CONFIRMATION: 0.23,
        DiscoveryStage.BASELINE: 0.23,
        DiscoveryStage.VOLUME: 0.23,
        DiscoveryStage.COMPLETED: 0.03,
    }

    def __init__(self):
        """Initialize progress monitor."""
        self._runs: Dict[str, Dict] = {}
        self._lock = threading.Lock()

    def initialize_run(
        self,
        run_id: str,
        category: Optional[str] = None,
        timeframe: str = "H1",
        symbols: Optional[List[str]] = None
    ) -> None:
        """
        Initialize tracking for a new discovery run.

        Args:
            run_id: Unique identifier for the run
            category: Discovery category (crypto, commodities, etc.)
            timeframe: Timeframe being tested
            symbols: List of symbols to be processed
        """
        with self._lock:
            self._runs[run_id] = {
                "category": category,
                "timeframe": timeframe,
                "symbols": symbols or [],
                "current_stage": DiscoveryStage.INITIALIZING,
                "stage_details": {
                    stage: StageProgress(stage=stage)
                    for stage in DiscoveryStage
                },
                "start_time": datetime.now(),
                "last_update": None,
            }

            logger.info(f"[{run_id}] Progress monitoring initialized")

    def parse_output(self, run_id: str, line: str) -> Optional[ProgressUpdate]:
        """
        Parse a line of subprocess output and update progress.

        Args:
            run_id: Run identifier
            line: Output line from discovery subprocess

        Returns:
            ProgressUpdate if progress changed, None otherwise
        """
        with self._lock:
            if run_id not in self._runs:
                logger.warning(f"[{run_id}] Unknown run ID in progress monitor")
                return None

            run_data = self._runs[run_id]
            current_stage = run_data["current_stage"]

            # Detect stage transitions
            new_stage = self._detect_stage(line)
            if new_stage and new_stage != current_stage:
                # Finalize previous stage
                if current_stage in run_data["stage_details"]:
                    run_data["stage_details"][current_stage].end_time = datetime.now()

                # Transition to new stage
                run_data["current_stage"] = new_stage
                run_data["stage_details"][new_stage].start_time = datetime.now()
                logger.info(f"[{run_id}] Stage transition: {current_stage} → {new_stage}")

            # Update current stage progress
            stage_details = run_data["stage_details"][run_data["current_stage"]]
            changed = self._update_stage_progress(stage_details, line, run_data.get("symbols", []))

            if changed:
                run_data["last_update"] = datetime.now()
                return self._create_progress_update(run_id, run_data)

            return None

    def _detect_stage(self, line: str) -> Optional[DiscoveryStage]:
        """Detect discovery stage from output line."""
        line_upper = line.upper()

        # Stage keywords from run_discovery.py output
        if "TRIGGER" in line_upper and ("ANALYZER" in line_upper or "STAGE" in line_upper):
            return DiscoveryStage.TRIGGER
        elif "CONFIRMATION" in line_upper and ("ANALYZER" in line_upper or "STAGE" in line_upper):
            return DiscoveryStage.CONFIRMATION
        elif "BASELINE" in line_upper and ("ANALYZER" in line_upper or "STAGE" in line_upper):
            return DiscoveryStage.BASELINE
        elif "VOLUME" in line_upper and ("ANALYZER" in line_upper or "STAGE" in line_upper):
            return DiscoveryStage.VOLUME
        elif "COMPLETED" in line_upper or "FINISHED" in line_upper:
            return DiscoveryStage.COMPLETED
        elif "ERROR" in line_upper or "FAILED" in line_upper:
            return DiscoveryStage.FAILED

        return None

    def _update_stage_progress(
        self,
        stage: StageProgress,
        line: str,
        symbols: List[str]
    ) -> bool:
        """
        Update stage progress from output line.

        Returns True if progress changed.
        """
        line_upper = line.upper()
        changed = False

        # Detect symbol processing
        # Pattern: "[EURUSD] Starting analysis..." or "Processing BTCF26.sim"
        symbol_match = re.search(r'\[([A-Z0-9_.]+)\]', line_upper)
        if symbol_match:
            symbol = symbol_match.group(1)
            if symbol != stage.current_symbol:
                # New symbol found
                if stage.current_symbol and stage.current_symbol not in str(stage.errors):
                    stage.completed_symbols += 1
                stage.current_symbol = symbol
                changed = True

        # Detect indicator testing
        # Pattern: "Testing CCI (period=14)" or "Indicator: RSI"
        indicator_patterns = [
            r'TESTING\s+([A-Z][A-Z0-9_]+)',
            r'INDICATOR:\s*([A-Z][A-Z0-9_]+)',
            r'PROCESSING\s+([A-Z][A-Z0-9_]+)',
        ]
        for pattern in indicator_patterns:
            match = re.search(pattern, line_upper)
            if match:
                indicator = match.group(1)
                if indicator != stage.current_indicator:
                    # Skip common non-indicator words
                    if indicator not in ['THE', 'AND', 'FOR', 'WITH', 'DATA']:
                        stage.current_indicator = indicator
                        stage.completed_indicators += 1
                        changed = True
                        break

        # Detect total counts
        # Pattern: "Testing 23 indicators on 5 symbols"
        total_match = re.search(r'TESTING\s+(\d+)\s+INDICATORS.*?(\d+)\s+SYMBOLS', line_upper)
        if total_match:
            stage.total_indicators = int(total_match.group(1))
            stage.total_symbols = int(total_match.group(2))
            changed = True

        # Detect errors
        if "ERROR" in line_upper and "FAILED" not in line_upper:
            error_msg = line.strip()
            if error_msg and error_msg not in stage.errors:
                stage.errors.append(error_msg)
                changed = True

        return changed

    def _create_progress_update(self, run_id: str, run_data: Dict) -> ProgressUpdate:
        """Create a progress update from current run state."""
        current_stage = run_data["current_stage"]
        stage_details = run_data["stage_details"][current_stage]

        # Calculate overall progress
        overall_progress = self._calculate_overall_progress(run_data)

        return ProgressUpdate(
            run_id=run_id,
            category=run_data.get("category"),
            timeframe=run_data.get("timeframe", "H1"),
            current_stage=current_stage,
            overall_progress=overall_progress,
            stage_progress=stage_details.stage_progress_pct,
            current_symbol=stage_details.current_symbol,
            current_indicator=stage_details.current_indicator,
            timestamp=datetime.now(),
            message=self._generate_status_message(current_stage, stage_details),
            stage_details=run_data["stage_details"],
        )

    def _calculate_overall_progress(self, run_data: Dict) -> float:
        """Calculate overall progress across all stages."""
        current_stage = run_data["current_stage"]
        stage_details = run_data["stage_details"]

        # Sum progress from completed stages
        total_progress = 0.0

        for stage in self.STAGE_ORDER:
            if stage == current_stage:
                # Add progress of current stage
                stage_progress = stage_details[stage].stage_progress_pct / 100.0
                total_progress += stage_progress * self.STAGE_WEIGHTS.get(stage, 0.2)
                break
            elif stage in stage_details and stage_details[stage].end_time:
                # Stage completed
                total_progress += self.STAGE_WEIGHTS.get(stage, 0.2) * 100

        return round(total_progress, 2)

    def _generate_status_message(self, stage: DiscoveryStage, details: StageProgress) -> str:
        """Generate human-readable status message."""
        if stage == DiscoveryStage.INITIALIZING:
            return "Initializing discovery pipeline..."

        if details.current_symbol:
            if details.current_indicator:
                return f"{stage.value.title()}: Testing {details.current_indicator} on {details.current_symbol}"
            else:
                return f"{stage.value.title()}: Processing {details.current_symbol}"
        else:
            return f"{stage.value.title()} stage in progress"

    def get_progress_update(self, run_id: str) -> Optional[ProgressUpdate]:
        """
        Get current progress update for a run.

        Args:
            run_id: Run identifier

        Returns:
            ProgressUpdate if run exists, None otherwise
        """
        with self._lock:
            if run_id not in self._runs:
                return None

            run_data = self._runs[run_id]
            return self._create_progress_update(run_id, run_data)

    def complete_run(self, run_id: str, success: bool = True) -> None:
        """
        Mark a run as completed or failed.

        Args:
            run_id: Run identifier
            success: True if completed successfully, False if failed
        """
        with self._lock:
            if run_id not in self._runs:
                return

            run_data = self._runs[run_id]
            final_stage = DiscoveryStage.COMPLETED if success else DiscoveryStage.FAILED
            run_data["current_stage"] = final_stage
            run_data["stage_details"][final_stage].start_time = datetime.now()
            run_data["stage_details"][final_stage].end_time = datetime.now()

            logger.info(f"[{run_id}] Run marked as {final_stage}")

    def cleanup_run(self, run_id: str) -> None:
        """
        Remove run from monitoring.

        Args:
            run_id: Run identifier
        """
        with self._lock:
            if run_id in self._runs:
                del self._runs[run_id]
                logger.info(f"[{run_id}] Cleaned up from progress monitor")
