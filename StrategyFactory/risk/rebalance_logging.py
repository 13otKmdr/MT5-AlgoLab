"""
Rebalancing Logger for Audit Trail

Provides specialized logging for portfolio rebalancing operations with
focus on audit trail requirements, including detailed records of all
rebalancing decisions, allocation changes, and rationale.
"""
import logging
import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path


class RebalanceLogger:
    """
    Specialized logger for portfolio rebalancing operations.

    Features:
    - Separate log files for rebalancing operations
    - Structured logging of allocation changes
    - Audit trail with timestamps and rationale
    - JSON export for compliance reporting
    """

    def __init__(self, log_dir: str = "output/rebalancing_logs"):
        """
        Initialize the rebalancing logger.

        Args:
            log_dir: Directory to store rebalancing log files
        """
        self.log_dir = log_dir
        self.logger = self._setup_logger()

    def _setup_logger(self) -> logging.Logger:
        """
        Set up a specialized logger for rebalancing operations.

        Returns:
            Configured logger instance
        """
        # Ensure log directory exists
        Path(self.log_dir).mkdir(parents=True, exist_ok=True)

        # Create filename based on date
        timestamp = datetime.now().strftime("%Y-%m-%d")
        log_file = os.path.join(self.log_dir, f"rebalancing_{timestamp}.log")

        # Configure logger
        logger = logging.getLogger("RebalanceLogger")
        logger.setLevel(logging.INFO)

        # Check if handlers already exist to avoid duplicate logs
        if not logger.handlers:
            # File Handler with detailed formatting
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)

            # Console Handler with simplified formatting
            console_handler = logging.StreamHandler()
            console_formatter = logging.Formatter(
                '%(levelname)s: %(message)s'
            )
            console_handler.setFormatter(console_formatter)
            logger.addHandler(console_handler)

        return logger

    def log_rebalance_recommendation(
        self,
        recommendation: Dict[str, Any],
        portfolio_config: Optional[Dict] = None
    ) -> None:
        """
        Log a complete rebalancing recommendation.

        Args:
            recommendation: RebalanceRecommendation dict with keys:
                - portfolio_id (str): Portfolio identifier
                - rebalance_type (str): Type of trigger (scheduled, threshold, etc.)
                - timestamp (str): ISO timestamp
                - allocations (list): List of strategy allocations
                - rationale (str): Overall rationale
            portfolio_config: Optional current portfolio config
        """
        self.logger.info("=" * 80)
        self.logger.info(f"REBALANCING RECOMMENDATION: {recommendation.get('portfolio_id', 'unknown')}")
        self.logger.info("=" * 80)

        # Log header info
        self.logger.info(f"Trigger: {recommendation.get('rebalance_type', 'unknown')}")
        self.logger.info(f"Timestamp: {recommendation.get('timestamp', 'unknown')}")
        self.logger.info(f"Strategies: {recommendation.get('strategies_adjusted', 0)}/{recommendation.get('total_strategies', 0)} adjusted")

        # Log allocation changes
        allocations = recommendation.get('allocations', [])
        if allocations:
            self.logger.info("\nAllocation Changes:")
            self.logger.info("-" * 80)
            for alloc in allocations:
                # Handle both dict and StrategyAllocation dataclass
                if isinstance(alloc, dict):
                    weight_change = alloc.get('weight_change', 0.0)
                    strategy_id = alloc.get('strategy_id', 'unknown')
                    symbol = alloc.get('symbol', 'unknown')
                    current_weight = alloc.get('current_weight', 0.0)
                    target_weight = alloc.get('target_weight', 0.0)
                    rationale = alloc.get('rationale', 'N/A')
                    performance_score = alloc.get('performance_score', 0.0)
                else:  # StrategyAllocation dataclass
                    weight_change = alloc.weight_change
                    strategy_id = alloc.strategy_id
                    symbol = alloc.symbol
                    current_weight = alloc.current_weight
                    target_weight = alloc.target_weight
                    rationale = alloc.rationale
                    performance_score = alloc.performance_score

                if abs(weight_change) > 0.001:  # Only log significant changes
                    direction = "INCREASE" if weight_change > 0 else "DECREASE"
                    self.logger.info(
                        f"  [{direction}] {strategy_id} "
                        f"({symbol}): "
                        f"{current_weight:.2%} → "
                        f"{target_weight:.2%} "
                        f"({weight_change:+.2%})"
                    )
                    self.logger.info(f"    Rationale: {rationale}")
                    self.logger.info(f"    Performance Score: {performance_score:.3f}")

        # Log rationale
        rationale = recommendation.get('rationale', '')
        if rationale:
            self.logger.info("\nOverall Rationale:")
            self.logger.info("-" * 80)
            self.logger.info(rationale)

        # Log risk metrics
        risk_metrics = recommendation.get('risk_metrics', {})
        if risk_metrics:
            self.logger.info("\nRisk Metrics:")
            self.logger.info("-" * 80)
            for metric, value in risk_metrics.items():
                self.logger.info(f"  {metric}: {value}")

        # Log estimated cost
        estimated_cost = recommendation.get('estimated_cost', 0.0)
        self.logger.info(f"\nEstimated Transaction Cost: {estimated_cost:.2%}")

        self.logger.info("=" * 80 + "\n")

    def log_rebalance_execution(
        self,
        portfolio_id: str,
        executed: bool,
        executed_by: str = "system",
        notes: str = ""
    ) -> None:
        """
        Log the execution of a rebalancing operation.

        Args:
            portfolio_id: Portfolio identifier
            executed: Whether rebalancing was executed
            executed_by: Who executed the rebalancing (system, user, etc.)
            notes: Additional notes about the execution
        """
        status = "EXECUTED" if executed else "SKIPPED"
        self.logger.info(f"REBALANCING {status}: {portfolio_id}")
        self.logger.info(f"Executed By: {executed_by}")

        if notes:
            self.logger.info(f"Notes: {notes}")

        self.logger.info("-" * 80)

    def log_rebalance_error(
        self,
        portfolio_id: str,
        error: Exception,
        context: Optional[Dict] = None
    ) -> None:
        """
        Log an error during rebalancing.

        Args:
            portfolio_id: Portfolio identifier
            error: Exception that occurred
            context: Optional context dict with additional information
        """
        self.logger.error(f"REBALANCING ERROR: {portfolio_id}")
        self.logger.error(f"Error Type: {type(error).__name__}")
        self.logger.error(f"Error Message: {str(error)}")

        if context:
            self.logger.error("Context:")
            for key, value in context.items():
                self.logger.error(f"  {key}: {value}")

        self.logger.error("-" * 80)

    def log_rebalance_trigger(
        self,
        portfolio_id: str,
        trigger_type: str,
        trigger_details: Optional[Dict] = None
    ) -> None:
        """
        Log when a rebalancing trigger occurs.

        Args:
            portfolio_id: Portfolio identifier
            trigger_type: Type of trigger (scheduled, threshold, etc.)
            trigger_details: Optional details about the trigger
        """
        self.logger.info(f"REBALANCING TRIGGER: {portfolio_id}")
        self.logger.info(f"Trigger Type: {trigger_type}")

        if trigger_details:
            self.logger.info("Trigger Details:")
            for key, value in trigger_details.items():
                self.logger.info(f"  {key}: {value}")

        self.logger.info("-" * 80)

    def export_audit_report(
        self,
        portfolio_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        output_file: Optional[str] = None
    ) -> str:
        """
        Export an audit report in JSON format.

        Args:
            portfolio_id: Portfolio identifier
            start_date: Optional start date (YYYY-MM-DD)
            end_date: Optional end date (YYYY-MM-DD)
            output_file: Optional output file path

        Returns:
            Path to the exported audit report
        """
        # Read log file and parse entries
        log_entries = self._parse_log_entries(portfolio_id, start_date, end_date)

        # Create audit report
        audit_report = {
            "portfolio_id": portfolio_id,
            "export_timestamp": datetime.now().isoformat(),
            "date_range": {
                "start": start_date or "not specified",
                "end": end_date or "not specified"
            },
            "total_entries": len(log_entries),
            "entries": log_entries
        }

        # Determine output file path
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = os.path.join(
                self.log_dir,
                f"audit_report_{portfolio_id}_{timestamp}.json"
            )

        # Write audit report
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(audit_report, f, indent=2, default=str)

        self.logger.info(f"Audit report exported to: {output_file}")

        return output_file

    def _parse_log_entries(
        self,
        portfolio_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict]:
        """
        Parse log entries for audit report.

        Args:
            portfolio_id: Portfolio identifier
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            List of parsed log entries
        """
        entries = []

        # Find all log files in the log directory
        if not os.path.exists(self.log_dir):
            return entries

        log_files = sorted([
            f for f in os.listdir(self.log_dir)
            if f.startswith("rebalancing_") and f.endswith(".log")
        ])

        for log_file in log_files:
            file_path = os.path.join(self.log_dir, log_file)

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        # Filter by portfolio_id and date range
                        if portfolio_id in line:
                            # Apply date filters if specified
                            if start_date and start_date not in line:
                                continue
                            if end_date and end_date not in line:
                                continue

                            entries.append({
                                "timestamp": line.split(" - ")[0] if " - " in line else "",
                                "message": line.strip()
                            })
            except Exception as e:
                self.logger.warning(f"Failed to parse log file {log_file}: {e}")

        return entries

    def get_recent_rebalances(
        self,
        portfolio_id: str,
        days: int = 30
    ) -> List[Dict]:
        """
        Get recent rebalancing operations for a portfolio.

        Args:
            portfolio_id: Portfolio identifier
            days: Number of days to look back

        Returns:
            List of recent rebalancing entries
        """
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date.replace(day=end_date.day - days)

        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")

        # Parse log entries
        entries = self._parse_log_entries(portfolio_id, start_str, end_str)

        # Filter for recommendation entries only
        recommendations = [
            e for e in entries
            if "REBALANCING RECOMMENDATION" in e.get("message", "")
        ]

        return recommendations


def setup_rebalance_logger(log_dir: str = "output/rebalancing_logs") -> RebalanceLogger:
    """
    Convenience function to set up a rebalance logger.

    Args:
        log_dir: Directory to store rebalancing log files

    Returns:
        Configured RebalanceLogger instance
    """
    return RebalanceLogger(log_dir=log_dir)
