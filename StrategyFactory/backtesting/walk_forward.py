"""
Walk-Forward Analysis Module for Strategy Factory
Implements rolling window analysis to detect overfitting and validate strategy robustness
"""
import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


class WalkForwardAnalyzer:
    """
    Performs walk-forward analysis by rolling a training window forward through data,
    testing on subsequent out-of-sample periods. This is the gold standard for
    detecting overfitted strategies.
    """

    def __init__(
        self,
        train_size_bars: int = 500,
        test_size_bars: int = 200,
        step_bars: int = 100,
        min_windows: int = 3,
        threshold_pct: float = 0.3
    ):
        """
        Initialize walk-forward analyzer with window parameters

        Args:
            train_size_bars: Number of bars to use for training/optimization
            test_size_bars: Number of bars to use for out-of-sample testing
            step_bars: Number of bars to step forward for each window
            min_windows: Minimum number of windows required for valid analysis
            threshold_pct: Threshold for degradation detection
        """
        self.train_size_bars = train_size_bars
        self.test_size_bars = test_size_bars
        self.step_bars = step_bars
        self.min_windows = min_windows
        self.threshold_pct = threshold_pct

        # Validate parameters
        if train_size_bars <= 0:
            raise ValueError("train_size_bars must be positive")
        if test_size_bars <= 0:
            raise ValueError("test_size_bars must be positive")
        if step_bars <= 0:
            raise ValueError("step_bars must be positive")
        if min_windows < 1:
            raise ValueError("min_windows must be at least 1")

    def generate_windows(self, total_bars: int) -> List[Dict[str, Any]]:
        """
        Generate rolling train/test window indices

        Args:
            total_bars: Total number of bars in the dataset

        Returns:
            List of dictionaries with 'train_start', 'train_end', 'test_start', 'test_end' indices
        """
        if total_bars < self.train_size_bars + self.test_size_bars:
            logger.warning(
                f"Insufficient data: {total_bars} bars < "
                f"{self.train_size_bars + self.test_size_bars} required"
            )
            return []

        windows = []
        current_pos = 0

        while True:
            train_start = current_pos
            train_end = current_pos + self.train_size_bars
            test_start = train_end
            test_end = test_start + self.test_size_bars

            # Check if we have enough data for this window
            if test_end > total_bars:
                break

            windows.append({
                'window_id': len(windows),
                'train_start': train_start,
                'train_end': train_end,
                'test_start': test_start,
                'test_end': test_end,
                'train_size': self.train_size_bars,
                'test_size': self.test_size_bars
            })

            # Step forward for next window
            current_pos += self.step_bars

        logger.info(f"Generated {len(windows)} walk-forward windows")
        return windows

    def validate_data_sufficiency(self, total_bars: int) -> Tuple[bool, str]:
        """
        Check if there's sufficient data for walk-forward analysis

        Args:
            total_bars: Total number of bars in dataset

        Returns:
            Tuple of (is_sufficient, message)
        """
        required_for_one_window = self.train_size_bars + self.test_size_bars

        if total_bars < required_for_one_window:
            return False, (
                f"Insufficient data: {total_bars} bars available, "
                f"at least {required_for_one_window} required for single window"
            )

        # Estimate number of windows
        estimated_windows = len(self.generate_windows(total_bars))

        if estimated_windows < self.min_windows:
            return False, (
                f"Insufficient windows: {estimated_windows} generated, "
                f"at least {self.min_windows} required. "
                f"Consider reducing step_bars ({self.step_bars}) or window sizes"
            )

        return True, f"Sufficient data for {estimated_windows} windows"

    def split_data(
        self,
        data: pd.DataFrame,
        window: Dict[str, Any]
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Split data into train and test sets based on window indices

        Args:
            data: Full dataset
            window: Window dictionary with train/test indices

        Returns:
            Tuple of (train_data, test_data)
        """
        train_data = data.iloc[
            window['train_start']:window['train_end']
        ].copy()

        test_data = data.iloc[
            window['test_start']:window['test_end']
        ].copy()

        return train_data, test_data

    def calculate_aggregate_metrics(self, window_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate aggregate metrics across all walk-forward windows

        Args:
            window_results: List of results from each window

        Returns:
            Dictionary with aggregate metrics
        """
        if not window_results:
            return {
                'num_windows': 0,
                'avg_profit': 0.0,
                'std_profit': 0.0,
                'avg_win_rate': 0.0,
                'std_win_rate': 0.0,
                'profitable_windows': 0,
                'profitable_window_pct': 0.0
            }

        # Extract metrics from each window
        profits = []
        win_rates = []
        profitable_count = 0

        for result in window_results:
            metrics = result.get('test_metrics', {})
            if not metrics:
                continue

            profits.append(metrics.get('total_profit', 0.0))
            win_rates.append(metrics.get('win_rate', 0.0))

            if metrics.get('total_profit', 0.0) > 0:
                profitable_count += 1

        if not profits:
            logger.warning("No valid metrics found in window results")
            return {
                'num_windows': len(window_results),
                'avg_profit': 0.0,
                'std_profit': 0.0,
                'avg_win_rate': 0.0,
                'std_win_rate': 0.0,
                'profitable_windows': 0,
                'profitable_window_pct': 0.0
            }

        profits_array = np.array(profits)
        win_rates_array = np.array(win_rates)

        return {
            'num_windows': len(window_results),
            'avg_profit': float(np.mean(profits_array)),
            'std_profit': float(np.std(profits_array)),
            'median_profit': float(np.median(profits_array)),
            'avg_win_rate': float(np.mean(win_rates_array)),
            'std_win_rate': float(np.std(win_rates_array)),
            'median_win_rate': float(np.median(win_rates_array)),
            'profitable_windows': profitable_count,
            'profitable_window_pct': float(profitable_count) / len(window_results),
            'total_profit': float(np.sum(profits_array)),
            'best_window_profit': float(np.max(profits_array)),
            'worst_window_profit': float(np.min(profits_array))
        }

    def detect_degradation(
        self,
        window_results: List[Dict[str, Any]],
        threshold_pct: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Detect performance degradation across walk-forward windows

        Args:
            window_results: List of results from each window
            threshold_pct: Percentage threshold for degradation warning (0.3 = 30%).
                           If None, uses self.threshold_pct.

        Returns:
            Dictionary with degradation analysis
        """
        if len(window_results) < 2:
            return {
                'has_degradation': False,
                'trend': 'insufficient_data',
                'first_half_avg': 0.0,
                'second_half_avg': 0.0,
                'degradation_pct': 0.0,
                'message': 'Insufficient windows for degradation analysis'
            }

        # Extract profits in order
        profits = []
        for result in window_results:
            metrics = result.get('test_metrics', {})
            profits.append(metrics.get('total_profit', 0.0))

        profits_array = np.array(profits)

        # Split into first half and second half
        mid_point = len(profits_array) // 2
        first_half = profits_array[:mid_point]
        second_half = profits_array[mid_point:]

        first_avg = float(np.mean(first_half)) if len(first_half) > 0 else 0.0
        second_avg = float(np.mean(second_half)) if len(second_half) > 0 else 0.0

        # Calculate degradation
        if first_avg > 0:
            degradation_pct = (first_avg - second_avg) / abs(first_avg)
        else:
            degradation_pct = 0.0

        # Use provided threshold or default from init
        thresh = threshold_pct if threshold_pct is not None else self.threshold_pct

        # Determine trend
        has_degradation = degradation_pct > thresh

        if has_degradation:
            trend = 'declining'
            message = (
                f"Performance degradation detected: {degradation_pct:.1%} decline "
                f"from first half (${first_avg:.2f}) to second half (${second_avg:.2f})"
            )
        elif degradation_pct < -thresh:
            trend = 'improving'
            message = (
                f"Performance improving: {abs(degradation_pct):.1%} improvement "
                f"from first half (${first_avg:.2f}) to second half (${second_avg:.2f})"
            )
        else:
            trend = 'stable'
            message = (
                f"Performance stable: {abs(degradation_pct):.1%} change "
                f"from first half (${first_avg:.2f}) to second half (${second_avg:.2f})"
            )

        return {
            'has_degradation': has_degradation,
            'trend': trend,
            'first_half_avg': first_avg,
            'second_half_avg': second_avg,
            'degradation_pct': degradation_pct,
            'message': message,
            'threshold_pct': thresh
        }

    def run(
        self,
        data: pd.DataFrame,
        strategy_class,
        strategy_params: Dict[str, Any],
        initial_balance: float = 10000.0,
        slippage_model = None
    ) -> Dict[str, Any]:
        """
        Execute walk-forward analysis on the provided data

        Args:
            data: Full price data dataset
            strategy_class: Strategy class to instantiate for each window
            strategy_params: Base parameters for strategy (will be optimized on train data)
            initial_balance: Starting account balance
            slippage_model: Optional slippage model for realistic trade execution

        Returns:
            Dictionary with walk-forward results including window-by-window metrics
        """
        from StrategyFactory.backtesting.engine import BacktestEngine

        total_bars = len(data)

        # Validate data sufficiency
        is_sufficient, message = self.validate_data_sufficiency(total_bars)
        if not is_sufficient:
            logger.error(message)
            return {
                'success': False,
                'error': message,
                'window_results': [],
                'aggregate_metrics': {},
                'degradation_analysis': {}
            }

        # Generate windows
        windows = self.generate_windows(total_bars)
        if not windows:
            return {
                'success': False,
                'error': 'Failed to generate walk-forward windows',
                'window_results': [],
                'aggregate_metrics': {},
                'degradation_analysis': {}
            }

        logger.info(f"Running walk-forward analysis with {len(windows)} windows")

        window_results = []

        for i, window in enumerate(windows, 1):
            logger.info(f"Processing window {i}/{len(windows)}")

            # Split data
            train_data, test_data = self.split_data(data, window)

            # Create strategy instance
            strategy = strategy_class(**strategy_params)

            # Run backtest on test data
            engine = BacktestEngine(strategy, initial_balance=initial_balance, slippage_model=slippage_model)
            test_result = engine.run(test_data)

            window_results.append({
                'window_id': i,
                'window': window,
                'test_metrics': test_result['metrics'],
                'test_positions': test_result.get('positions', [])
            })

        # Calculate aggregate metrics
        aggregate_metrics = self.calculate_aggregate_metrics(window_results)

        # Detect degradation
        degradation_analysis = self.detect_degradation(window_results)

        logger.info(
            f"Walk-forward complete: {aggregate_metrics['num_windows']} windows, "
            f"Avg Profit: ${aggregate_metrics['avg_profit']:.2f}, "
            f"Profitable Windows: {aggregate_metrics['profitable_window_pct']:.1%}"
        )

        return {
            'success': True,
            'window_results': window_results,
            'aggregate_metrics': aggregate_metrics,
            'degradation_analysis': degradation_analysis,
            'parameters': {
                'train_size_bars': self.train_size_bars,
                'test_size_bars': self.test_size_bars,
                'step_bars': self.step_bars,
                'min_windows': self.min_windows
            }
        }
