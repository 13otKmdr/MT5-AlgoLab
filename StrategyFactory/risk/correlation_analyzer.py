"""
Strategy Correlation Analyzer
Calculates correlation matrix between strategies based on historical performance
"""
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)


class CorrelationAnalyzer:
    """
    Analyzes correlation between trading strategies.

    Correlation helps identify concentration risk - highly correlated strategies
    may all fail together in certain market conditions.

    Supports correlation calculation based on:
    - Daily returns series (PnL per day/period)
    - Performance metrics (win_rate, sharpe_ratio, etc.)
    """

    def __init__(self):
        """Initialize correlation analyzer"""
        self.correlation_cache = {}  # Cache for calculated matrices

    def calculate_correlation_matrix(
        self,
        strategy_data: Dict[int, List[Dict]],
        method: str = "pearson",
        metric: str = "total_pnl"
    ) -> Dict[Tuple[int, int], float]:
        """
        Calculate correlation matrix between strategies.

        Args:
            strategy_data: Dictionary mapping strategy_id to list of performance records.
                         Each record should have a date and the specified metric.
                Example: {
                    1: [{"date": "2024-01-01", "total_pnl": 100}, ...],
                    2: [{"date": "2024-01-01", "total_pnl": -50}, ...]
                }
            method: Correlation method - "pearson" or "spearman"
            metric: Metric to correlate - "total_pnl", "win_rate", "sharpe_ratio", etc.

        Returns:
            Dictionary mapping (strategy_id_1, strategy_id_2) to correlation coefficient.
            Correlation values range from -1 (perfectly negative) to +1 (perfectly positive).
            Only includes pairs where both strategies have sufficient data.
        """
        try:
            if not strategy_data:
                logger.warning("No strategy data provided for correlation calculation")
                return {}

            # Validate method
            if method not in ["pearson", "spearman"]:
                logger.warning(f"Invalid correlation method '{method}', defaulting to 'pearson'")
                method = "pearson"

            # Build aligned time series for each strategy
            aligned_series = self._align_time_series(strategy_data, metric)

            if len(aligned_series) < 2:
                logger.warning("Need at least 2 strategies with valid data for correlation")
                return {}

            # Calculate correlations for all pairs
            correlation_matrix = {}
            strategy_ids = list(aligned_series.keys())

            for i, strat_a in enumerate(strategy_ids):
                for strat_b in strategy_ids[i:]:  # Include diagonal
                    series_a = aligned_series[strat_a]
                    series_b = aligned_series[strat_b]

                    # Calculate correlation
                    if method == "pearson":
                        corr = self._pearson_correlation(series_a, series_b)
                    else:  # spearman
                        corr = self._spearman_correlation(series_a, series_b)

                    # Only store if valid correlation
                    if corr is not None:
                        correlation_matrix[(strat_a, strat_b)] = corr
                        if strat_a != strat_b:
                            correlation_matrix[(strat_b, strat_a)] = corr

            logger.info(
                f"Calculated {method} correlation matrix for {len(strategy_ids)} strategies "
                f"using metric '{metric}'"
            )

            return correlation_matrix

        except Exception as e:
            logger.error(f"Failed to calculate correlation matrix: {e}")
            return {}

    def _align_time_series(
        self,
        strategy_data: Dict[int, List[Dict]],
        metric: str
    ) -> Dict[int, List[float]]:
        """
        Align time series data across strategies by date.

        Args:
            strategy_data: Strategy performance records by strategy_id
            metric: Metric to extract from records

        Returns:
            Dictionary mapping strategy_id to list of metric values aligned by date.
            Only includes dates where ALL strategies have data.
        """
        try:
            # Extract dates and values for each strategy
            series_by_strategy = {}
            all_dates = set()

            for strategy_id, records in strategy_data.items():
                if not records:
                    continue

                # Create dict of date -> metric value
                date_values = {}
                for record in records:
                    date = record.get("date") or record.get("snapshot_date")
                    value = record.get(metric)

                    if date and value is not None:
                        date_values[date] = float(value)
                        all_dates.add(date)

                if date_values:
                    series_by_strategy[strategy_id] = date_values

            # Find common dates (intersection)
            if not series_by_strategy:
                return {}

            common_dates = set.intersection(*[set(d.keys()) for d in series_by_strategy.values()])

            if not common_dates:
                logger.warning("No common dates found across strategies")
                return {}

            # Sort dates for consistent ordering
            sorted_dates = sorted(common_dates)

            # Build aligned series
            aligned = {}
            for strategy_id, date_values in series_by_strategy.items():
                aligned[strategy_id] = [date_values[date] for date in sorted_dates]

            logger.info(
                f"Aligned {len(sorted_dates)} time periods across {len(aligned)} strategies "
                f"for metric '{metric}'"
            )

            return aligned

        except Exception as e:
            logger.error(f"Failed to align time series: {e}")
            return {}

    def _pearson_correlation(self, x: List[float], y: List[float]) -> Optional[float]:
        """
        Calculate Pearson correlation coefficient between two series.

        Args:
            x: First series of values
            y: Second series of values (same length as x)

        Returns:
            Correlation coefficient between -1 and 1, or None if calculation fails
        """
        try:
            if len(x) != len(y):
                logger.warning(f"Series length mismatch: {len(x)} vs {len(y)}")
                return None

            if len(x) < 2:
                logger.warning("Need at least 2 data points for correlation")
                return None

            n = len(x)

            # Calculate means
            mean_x = statistics.mean(x)
            mean_y = statistics.mean(y)

            # Calculate sum of squared deviations and cross-products
            ss_x = sum((xi - mean_x) ** 2 for xi in x)
            ss_y = sum((yi - mean_y) ** 2 for yi in y)
            covariance = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))

            # Avoid division by zero
            if ss_x == 0 or ss_y == 0:
                logger.warning("Zero variance detected, cannot calculate correlation")
                return 0.0

            # Pearson correlation: covariance / (std_x * std_y)
            # which simplifies to: sum_xy / sqrt(sum_x^2 * sum_y^2)
            correlation = covariance / statistics.sqrt(ss_x * ss_y)

            # Clamp to valid range [-1, 1] (handle floating point errors)
            correlation = max(-1.0, min(1.0, correlation))

            return correlation

        except Exception as e:
            logger.error(f"Failed to calculate Pearson correlation: {e}")
            return None

    def _spearman_correlation(self, x: List[float], y: List[float]) -> Optional[float]:
        """
        Calculate Spearman rank correlation coefficient between two series.

        Args:
            x: First series of values
            y: Second series of values (same length as x)

        Returns:
            Correlation coefficient between -1 and 1, or None if calculation fails
        """
        try:
            if len(x) != len(y):
                logger.warning(f"Series length mismatch: {len(x)} vs {len(y)}")
                return None

            if len(x) < 2:
                logger.warning("Need at least 2 data points for correlation")
                return None

            # Convert to ranks (handle ties by average rank)
            def rank_series(series):
                """Convert series to ranks, averaging ties"""
                sorted_pairs = sorted(((val, idx) for idx, val in enumerate(series)))
                ranks = [0] * len(series)
                i = 0
                while i < len(sorted_pairs):
                    j = i
                    while j < len(sorted_pairs) and sorted_pairs[j][0] == sorted_pairs[i][0]:
                        j += 1
                    # Assign average rank to tied values
                    avg_rank = (i + j + 1) / 2.0
                    for k in range(i, j):
                        ranks[sorted_pairs[k][1]] = avg_rank
                    i = j
                return ranks

            rank_x = rank_series(x)
            rank_y = rank_series(y)

            # Calculate Pearson correlation on ranks
            return self._pearson_correlation(rank_x, rank_y)

        except Exception as e:
            logger.error(f"Failed to calculate Spearman correlation: {e}")
            return None

    def get_high_correlation_pairs(
        self,
        correlation_matrix: Dict[Tuple[int, int], float],
        threshold: float = 0.7
    ) -> List[Tuple[int, int, float]]:
        """
        Identify strategy pairs with correlation above threshold.

        Args:
            correlation_matrix: Correlation matrix from calculate_correlation_matrix()
            threshold: Correlation threshold (default: 0.7 for high correlation)

        Returns:
            List of tuples (strategy_id_1, strategy_id_2, correlation) sorted by
            correlation descending. Excludes self-correlations (diagonal).
        """
        try:
            high_corr_pairs = []

            for (strat_a, strat_b), corr in correlation_matrix.items():
                # Skip self-correlations
                if strat_a == strat_b:
                    continue

                # Check if above threshold (positive or negative)
                if abs(corr) >= threshold:
                    high_corr_pairs.append((strat_a, strat_b, corr))

            # Sort by absolute correlation descending
            high_corr_pairs.sort(key=lambda x: abs(x[2]), reverse=True)

            logger.info(
                f"Found {len(high_corr_pairs)} highly correlated pairs "
                f"(threshold={threshold})"
            )

            return high_corr_pairs

        except Exception as e:
            logger.error(f"Failed to get high correlation pairs: {e}")
            return []

    def calculate_portfolio_correlation_risk(
        self,
        correlation_matrix: Dict[Tuple[int, int], float],
        strategy_weights: Dict[int, float]
    ) -> Dict[str, float]:
        """
        Calculate portfolio-level correlation risk metrics.

        Args:
            correlation_matrix: Correlation matrix from calculate_correlation_matrix()
            strategy_weights: Dictionary mapping strategy_id to weight (e.g., 0.10 for 10%)

        Returns:
            Dictionary with risk metrics:
                - average_correlation: Mean pairwise correlation in portfolio
                - max_correlation: Maximum pairwise correlation
                - min_correlation: Minimum pairwise correlation
                - highly_correlated_count: Number of pairs with correlation > 0.7
                - concentration_risk: "Low", "Medium", or "High" based on correlations
        """
        try:
            if not correlation_matrix or not strategy_weights:
                logger.warning("Insufficient data for portfolio correlation risk calculation")
                return {}

            # Extract pairwise correlations (exclude diagonal)
            correlations = []
            for (strat_a, strat_b), corr in correlation_matrix.items():
                if strat_a != strat_b and strat_a in strategy_weights and strat_b in strategy_weights:
                    correlations.append(abs(corr))  # Use absolute value for risk

            if not correlations:
                logger.warning("No valid correlations found for portfolio risk calculation")
                return {}

            # Calculate metrics
            avg_correlation = statistics.mean(correlations)
            max_correlation = max(correlations)
            min_correlation = min(correlations)

            # Count highly correlated pairs
            highly_correlated = sum(1 for c in correlations if c > 0.7)

            # Determine concentration risk level
            if avg_correlation > 0.7 or highly_correlated > len(correlations) * 0.5:
                concentration_risk = "High"
            elif avg_correlation > 0.5 or highly_correlated > len(correlations) * 0.3:
                concentration_risk = "Medium"
            else:
                concentration_risk = "Low"

            result = {
                "average_correlation": round(avg_correlation, 3),
                "max_correlation": round(max_correlation, 3),
                "min_correlation": round(min_correlation, 3),
                "highly_correlated_count": highly_correlated,
                "total_pairs": len(correlations),
                "concentration_risk": concentration_risk
            }

            logger.info(
                f"Portfolio correlation risk: {concentration_risk} "
                f"(avg_corr={avg_correlation:.3f}, max={max_correlation:.3f})"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to calculate portfolio correlation risk: {e}")
            return {}

    def format_correlation_matrix(
        self,
        correlation_matrix: Dict[Tuple[int, int], float],
        strategy_names: Optional[Dict[int, str]] = None
    ) -> str:
        """
        Format correlation matrix as human-readable table.

        Args:
            correlation_matrix: Correlation matrix from calculate_correlation_matrix()
            strategy_names: Optional mapping of strategy_id to display name

        Returns:
            Formatted string representation of correlation matrix
        """
        try:
            if not correlation_matrix:
                return "No correlation data available"

            # Get unique strategy IDs
            strategy_ids = sorted(set(a for a, _ in correlation_matrix.keys()))

            if not strategy_ids:
                return "Empty correlation matrix"

            # Build header
            names = strategy_names or {}
            header = "           " + "  ".join(
                f"{names.get(sid, f'S{sid}'):>8}" for sid in strategy_ids
            )

            # Build rows
            rows = []
            for i, strat_a in enumerate(strategy_ids):
                row_values = []
                for j, strat_b in enumerate(strategy_ids):
                    corr = correlation_matrix.get((strat_a, strat_b), 0.0)
                    # Format: 1.000 for diagonal, 3 decimals otherwise
                    if strat_a == strat_b:
                        row_values.append("  1.000")
                    else:
                        row_values.append(f"{corr:7.3f}" if corr else "   ----")

                row_label = f"{names.get(strat_a, f'S{strat_a}'):>8}"
                rows.append(f"{row_label}: " + "  ".join(row_values))

            # Combine
            output = [header] + rows
            return "\n".join(output)

        except Exception as e:
            logger.error(f"Failed to format correlation matrix: {e}")
            return f"Error formatting matrix: {e}"

    def clear_cache(self):
        """Clear cached correlation matrices"""
        self.correlation_cache.clear()
        logger.info("Correlation cache cleared")
