"""
Data Quality Validator - Validates price data before discovery runs

Detects gaps, missing bars, and suspicious data that could undermine backtest reliability.

Features:
- Coverage validation (checks if sufficient bars are present)
- Gap detection (finds missing bars > threshold)
- Weekend gap distinction (separates weekend gaps from weekday gaps)
- Validation orchestration (runs all checks and returns comprehensive result)

Usage:
    validator = DataQualityValidator()

    # Full validation
    result = validator.validate(df, "EURUSD", "H1")
    if result['status'] == 'fail':
        print(f"Validation failed: {result['issues']}")

    # Individual checks
    coverage = validator.validate_coverage(df, "H1", min_bars=1000)
    gaps = validator.detect_gaps(df, "H1")
    weekend_gaps = validator.distinguish_weekend_gaps(gaps)
"""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class DataQualityValidator:
    """Validate price data quality before discovery runs"""

    # Default thresholds for validation
    DEFAULT_MAX_GAP_HOURS = 4  # Flag gaps larger than this
    DEFAULT_MIN_BARS_MULTIPLIER = 0.9  # Require 90% of expected bars

    def __init__(
        self,
        max_gap_hours: float = DEFAULT_MAX_GAP_HOURS,
        min_bars_multiplier: float = DEFAULT_MIN_BARS_MULTIPLIER
    ):
        """
        Initialize data quality validator

        Args:
            max_gap_hours: Maximum gap size in hours before flagging (default: 4)
            min_bars_multiplier: Minimum percentage of expected bars (default: 0.9 = 90%)
        """
        self.max_gap_hours = max_gap_hours
        self.min_bars_multiplier = min_bars_multiplier

        logger.debug(
            f"Initialized DataQualityValidator: max_gap={max_gap_hours}h, "
            f"min_bars_mult={min_bars_multiplier}"
        )

    def validate_coverage(
        self,
        df: pd.DataFrame,
        timeframe: str,
        min_bars: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Validate data coverage (check bar count sufficiency)

        Args:
            df: DataFrame with 'time' column
            timeframe: Timeframe string (e.g., "H1", "D1")
            min_bars: Optional minimum bar count (if None, calculated from date range)

        Returns:
            Dict with:
                - passed (bool): Whether coverage is sufficient
                - actual_bars (int): Actual number of bars
                - expected_bars (int): Expected number of bars
                - coverage_pct (float): Percentage of expected bars present
                - message (str): Human-readable result
        """
        if df is None or len(df) == 0:
            return {
                'passed': False,
                'actual_bars': 0,
                'expected_bars': 0,
                'coverage_pct': 0.0,
                'message': 'No data to validate'
            }

        actual_bars = len(df)
        expected_bars = min_bars if min_bars else self._calculate_expected_bars(df, timeframe)
        coverage_pct = (actual_bars / expected_bars * 100) if expected_bars > 0 else 0

        passed = coverage_pct >= (self.min_bars_multiplier * 100)

        return {
            'passed': passed,
            'actual_bars': actual_bars,
            'expected_bars': expected_bars,
            'coverage_pct': round(coverage_pct, 2),
            'message': f'Coverage: {actual_bars}/{expected_bars} bars ({coverage_pct:.1f}%)'
        }

    def detect_gaps(
        self,
        df: pd.DataFrame,
        timeframe: str
    ) -> List[Dict[str, Any]]:
        """
        Detect gaps in price data

        Args:
            df: DataFrame with 'time' column (must be sorted)
            timeframe: Timeframe string (e.g., "H1", "D1")

        Returns:
            List of gap dicts with:
                - start (datetime): Gap start time
                - end (datetime): Gap end time
                - duration_hours (float): Gap duration in hours
                - missing_bars (int): Number of missing bars
        """
        if df is None or len(df) < 2:
            return []

        # Ensure dataframe is sorted by time
        df = df.sort_values('time').reset_index(drop=True)

        # Get expected interval in hours
        interval_hours = self._timeframe_to_hours(timeframe)
        if interval_hours is None:
            logger.warning(f"Unknown timeframe: {timeframe}")
            return []

        gaps = []
        for i in range(1, len(df)):
            prev_time = df.loc[i-1, 'time']
            curr_time = df.loc[i, 'time']

            # Calculate actual difference
            diff = curr_time - prev_time
            diff_hours = diff.total_seconds() / 3600

            # If gap is larger than expected interval, record it
            if diff_hours > interval_hours * 1.1:  # 10% tolerance for minor delays
                missing_bars = int(round(diff_hours / interval_hours)) - 1

                gaps.append({
                    'start': prev_time,
                    'end': curr_time,
                    'duration_hours': round(diff_hours, 2),
                    'missing_bars': missing_bars
                })

        return gaps

    def distinguish_weekend_gaps(
        self,
        gaps: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Classify gaps into weekend vs weekday gaps

        Args:
            gaps: List of gap dicts from detect_gaps()

        Returns:
            Dict with:
                - weekend (list): Gaps that occur during weekend
                - weekday (list): Gaps that occur during weekday
        """
        weekend_gaps = []
        weekday_gaps = []

        for gap in gaps:
            if self._is_weekend_gap(gap):
                weekend_gaps.append(gap)
            else:
                weekday_gaps.append(gap)

        return {
            'weekend': weekend_gaps,
            'weekday': weekday_gaps
        }

    def validate(
        self,
        df: pd.DataFrame,
        symbol: str,
        timeframe: str
    ) -> Dict[str, Any]:
        """
        Run full validation orchestration

        Args:
            df: DataFrame with 'time' column
            symbol: Trading symbol (for logging)
            timeframe: Timeframe string (e.g., "H1", "D1")

        Returns:
            Dict with:
                - status (str): 'pass', 'warn', or 'fail'
                - issues (list): List of issue descriptions
                - coverage (dict): Coverage validation result
                - gaps (list): All detected gaps
                - weekend_gaps (list): Weekend gaps (not flagged as errors)
                - weekday_gaps (list): Weekday gaps (flagged as issues)
        """
        issues = []

        # Run coverage validation
        coverage = self.validate_coverage(df, timeframe)
        if not coverage['passed']:
            issues.append(f"Insufficient data coverage: {coverage['message']}")

        # Run gap detection
        gaps = self.detect_gaps(df, timeframe)

        # Classify gaps
        classified = self.distinguish_weekend_gaps(gaps)
        weekday_gaps = classified['weekday']
        weekend_gaps = classified['weekend']

        # Flag weekday gaps larger than threshold
        critical_gaps = [g for g in weekday_gaps if g['duration_hours'] > self.max_gap_hours]
        if critical_gaps:
            issues.append(
                f"Found {len(critical_gaps)} weekday gaps > {self.max_gap_hours}h: "
                f"{[g['duration_hours'] for g in critical_gaps[:3]]}..."
            )

        # Determine overall status
        status = 'pass'
        if critical_gaps:
            status = 'fail'
        elif not coverage['passed'] or len(weekday_gaps) > 0:
            status = 'warn'

        logger.info(
            f"Validation for {symbol} {timeframe}: status={status}, "
            f"coverage={coverage['coverage_pct']:.1f}%, "
            f"gaps={len(gaps)} ({len(weekday_gaps)} weekday, {len(weekend_gaps)} weekend)"
        )

        return {
            'status': status,
            'issues': issues,
            'coverage': coverage,
            'gaps': gaps,
            'weekend_gaps': weekend_gaps,
            'weekday_gaps': weekday_gaps
        }

    # =========================================================================
    # Private Helper Methods
    # =========================================================================

    def _calculate_expected_bars(self, df: pd.DataFrame, timeframe: str) -> int:
        """
        Calculate expected number of bars based on date range

        Args:
            df: DataFrame with 'time' column
            timeframe: Timeframe string

        Returns:
            Expected number of bars
        """
        if len(df) == 0:
            return 0

        start_date = df['time'].min()
        end_date = df['time'].max()
        total_hours = (end_date - start_date).total_seconds() / 3600

        interval_hours = self._timeframe_to_hours(timeframe)
        if interval_hours is None:
            return len(df)  # Cannot calculate, return actual

        # Expected bars = total hours / interval hours
        expected = int(total_hours / interval_hours) + 1

        return expected

    def _timeframe_to_hours(self, timeframe: str) -> Optional[float]:
        """
        Convert timeframe string to hours

        Args:
            timeframe: Timeframe string (e.g., "M1", "M5", "H1", "H4", "D1")

        Returns:
            Hours per bar or None if unknown timeframe
        """
        timeframe_map = {
            'M1': 1/60,
            'M5': 5/60,
            'M15': 15/60,
            'M30': 30/60,
            'H1': 1,
            'H4': 4,
            'D1': 24,
            'W1': 24*7,
        }
        return timeframe_map.get(timeframe.upper())

    def _is_weekend_gap(self, gap: Dict[str, Any]) -> bool:
        """
        Check if a gap occurs during weekend

        Args:
            gap: Gap dict from detect_gaps()

        Returns:
            True if gap spans weekend hours
        """
        start = gap['start']
        end = gap['end']

        # Check if any part of gap is on Saturday (5) or Sunday (6)
        current = start + timedelta(hours=1)
        while current < end:
            if current.isoweekday() in [6, 7]:  # Saturday or Sunday
                return True
            current += timedelta(hours=1)

        return False
