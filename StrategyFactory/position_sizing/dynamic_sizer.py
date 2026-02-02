"""
Dynamic Position Sizer
Calculates performance-based position sizing for portfolio rebalancing.
"""
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class SizingMethod(Enum):
    """Position sizing methods"""
    FIXED = "fixed"  # Fixed risk percentage regardless of performance
    LINEAR = "linear"  # Linear scaling based on performance score
    EXPONENTIAL = "exponential"  # Exponential scaling for high performers
    KELLY = "kelly"  # Kelly criterion approximation


@dataclass
class PerformanceMetrics:
    """Strategy performance metrics for sizing calculations"""
    win_rate: float
    profit_factor: float
    recent_trades: int
    avg_win: float
    avg_loss: float
    max_drawdown: float
    sharpe_ratio: Optional[float] = None


@dataclass
class SizingRecommendation:
    """Position sizing recommendation for a strategy"""
    symbol: str
    strategy_id: str
    base_risk_percent: float
    adjusted_risk_percent: float
    performance_score: float
    rationale: str
    sizing_method: SizingMethod


class DynamicPositionSizer:
    """
    Calculates dynamic position sizes based on strategy performance.

    Adjusts position allocation based on:
    - Win rate (higher wins -> larger size)
    - Profit factor (reward:risk ratio)
    - Recent performance trend
    - Maximum drawdown limits
    """

    def __init__(
        self,
        base_risk_percent: float = 0.01,
        max_risk_percent: float = 0.03,
        min_risk_percent: float = 0.005,
        sizing_method: SizingMethod = SizingMethod.LINEAR,
        min_trades_for_confidence: int = 20
    ):
        """
        Initialize the dynamic position sizer.

        Args:
            base_risk_percent: Base risk percentage (e.g., 0.01 = 1%)
            max_risk_percent: Maximum risk regardless of performance (e.g., 0.03 = 3%)
            min_risk_percent: Minimum risk for underperforming strategies (e.g., 0.005 = 0.5%)
            sizing_method: Method to use for sizing calculations
            min_trades_for_confidence: Minimum trades before trusting performance metrics
        """
        self.base_risk = base_risk_percent
        self.max_risk = max_risk_percent
        self.min_risk = min_risk_percent
        self.sizing_method = sizing_method
        self.min_trades = min_trades_for_confidence

        # Performance cache for strategy metrics
        self._performance_cache: Dict[str, PerformanceMetrics] = {}

    def calculate_performance_score(
        self,
        metrics: PerformanceMetrics
    ) -> float:
        """
        Calculate a composite performance score (0.0 to 1.0+).

        Scoring factors:
        - Win rate (weight: 0.4)
        - Profit factor (weight: 0.4)
        - Drawdown penalty (weight: -0.2)

        Args:
            metrics: Strategy performance metrics

        Returns:
            Performance score (typically 0.0 to 1.5, can be negative)
        """
        # Win rate component (0.5 = breakeven, >0.5 is good)
        win_score = (metrics.win_rate - 0.5) * 2  # -1.0 to 1.0

        # Profit factor component (1.0 = breakeven, >1.0 is good)
        # Log scale prevents extreme values
        if metrics.profit_factor > 0:
            profit_score = min((metrics.profit_factor - 1.0) / 2.0, 1.0)
        else:
            profit_score = -1.0

        # Drawdown penalty (less drawdown = better)
        drawdown_penalty = min(metrics.max_drawdown / 0.20, 1.0)  # 20% DD = max penalty

        # Composite score with weights
        score = (
            win_score * 0.4 +
            profit_score * 0.4 -
            drawdown_penalty * 0.2
        )

        # Adjust for trade count confidence
        confidence = min(metrics.recent_trades / self.min_trades, 1.0)
        adjusted_score = score * confidence

        logger.debug(
            f"Performance score: {score:.3f} (confidence: {confidence:.2f}, "
            f"win: {win_score:.3f}, profit: {profit_score:.3f}, dd: {drawdown_penalty:.3f})"
        )

        return max(adjusted_score, -1.0)  # Floor at -1.0

    def calculate_size_adjustment(
        self,
        performance_score: float,
        sizing_method: Optional[SizingMethod] = None
    ) -> float:
        """
        Calculate size multiplier based on performance score.

        Args:
            performance_score: Composite performance score
            sizing_method: Sizing method to use (defaults to instance method)

        Returns:
            Size multiplier (e.g., 0.5 = half size, 2.0 = double size)
        """
        method = sizing_method or self.sizing_method

        if method == SizingMethod.FIXED:
            return 1.0

        elif method == SizingMethod.LINEAR:
            # Linear scaling: score 0.0 = 1.0x, score 1.0 = 2.0x, score -0.5 = 0.5x
            multiplier = 1.0 + performance_score
            return max(0.1, min(multiplier, 3.0))

        elif method == SizingMethod.EXPONENTIAL:
            # Exponential scaling: more aggressive for high performers
            if performance_score > 0:
                multiplier = 1.0 + (performance_score ** 1.5)
            else:
                multiplier = 1.0 + performance_score  # Linear for negative
            return max(0.1, min(multiplier, 4.0))

        elif method == SizingMethod.KELLY:
            # Simplified Kelly: (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
            # This requires win/loss amounts, approximate with score
            if performance_score > 0.2:  # Only use Kelly for positive edge
                multiplier = 1.0 + (performance_score * 1.5)
            else:
                multiplier = 0.5  # Conservative for weak strategies
            return max(0.1, min(multiplier, 2.5))

        else:
            logger.warning(f"Unknown sizing method: {method}, using FIXED")
            return 1.0

    def get_position_size(
        self,
        symbol: str,
        strategy_id: str,
        metrics: Optional[PerformanceMetrics] = None,
        sizing_method: Optional[SizingMethod] = None
    ) -> SizingRecommendation:
        """
        Get recommended position size for a strategy.

        Args:
            symbol: Trading symbol (e.g., "EURUSD")
            strategy_id: Unique strategy identifier
            metrics: Performance metrics (uses cached if None)
            sizing_method: Override sizing method

        Returns:
            SizingRecommendation with details
        """
        # Use cached metrics if not provided
        if metrics is None:
            metrics = self._performance_cache.get(strategy_id)

        # Default metrics if insufficient data
        if metrics is None or metrics.recent_trades < self.min_trades:
            logger.info(
                f"Insufficient trade history for {strategy_id} "
                f"({metrics.recent_trades if metrics else 0} trades). Using base risk."
            )
            return SizingRecommendation(
                symbol=symbol,
                strategy_id=strategy_id,
                base_risk_percent=self.base_risk,
                adjusted_risk_percent=self.base_risk,
                performance_score=0.0,
                rationale="Insufficient trade history, using base risk",
                sizing_method=SizingMethod.FIXED
            )

        # Calculate performance score
        performance_score = self.calculate_performance_score(metrics)

        # Calculate size multiplier
        multiplier = self.calculate_size_adjustment(performance_score, sizing_method)

        # Calculate adjusted risk
        adjusted_risk = self.base_risk * multiplier

        # Apply bounds
        adjusted_risk = max(self.min_risk, min(adjusted_risk, self.max_risk))

        # Generate rationale
        rationale = self._generate_rationale(performance_score, multiplier, metrics)

        recommendation = SizingRecommendation(
            symbol=symbol,
            strategy_id=strategy_id,
            base_risk_percent=self.base_risk,
            adjusted_risk_percent=adjusted_risk,
            performance_score=performance_score,
            rationale=rationale,
            sizing_method=sizing_method or self.sizing_method
        )

        logger.info(
            f"Position sizing for {strategy_id}: {adjusted_risk:.2%} risk "
            f"(base: {self.base_risk:.2%}, score: {performance_score:.2f}, "
            f"multiplier: {multiplier:.2f}x)"
        )

        return recommendation

    def _generate_rationale(
        self,
        performance_score: float,
        multiplier: float,
        metrics: PerformanceMetrics
    ) -> str:
        """Generate human-readable rationale for sizing decision"""
        parts = []

        # Performance description
        if performance_score >= 0.8:
            perf_desc = "Excellent"
        elif performance_score >= 0.4:
            perf_desc = "Good"
        elif performance_score >= 0.0:
            perf_desc = "Moderate"
        elif performance_score >= -0.3:
            perf_desc = "Below average"
        else:
            perf_desc = "Poor"

        parts.append(f"Performance: {perf_desc} (score: {performance_score:.2f})")

        # Key metrics
        parts.append(f"Win rate: {metrics.win_rate:.1%}")
        parts.append(f"Profit factor: {metrics.profit_factor:.2f}")

        if metrics.max_drawdown > 0.10:
            parts.append(f"High drawdown: {metrics.max_drawdown:.1%}")

        # Size adjustment
        if multiplier > 1.2:
            parts.append(f"↑ Increased size ({multiplier:.1f}x)")
        elif multiplier < 0.8:
            parts.append(f"↓ Decreased size ({multiplier:.1f}x)")
        else:
            parts.append(f"→ Base size maintained")

        return " | ".join(parts)

    def update_metrics(
        self,
        strategy_id: str,
        metrics: PerformanceMetrics
    ):
        """
        Update cached performance metrics for a strategy.

        Args:
            strategy_id: Unique strategy identifier
            metrics: Current performance metrics
        """
        self._performance_cache[strategy_id] = metrics
        logger.debug(
            f"Updated metrics for {strategy_id}: "
            f"WR={metrics.win_rate:.2%}, PF={metrics.profit_factor:.2f}, "
            f"Trades={metrics.recent_trades}"
        )

    def get_metrics(self, strategy_id: str) -> Optional[PerformanceMetrics]:
        """Get cached metrics for a strategy"""
        return self._performance_cache.get(strategy_id)

    def calculate_portfolio_sizes(
        self,
        strategy_configs: List[Dict]
    ) -> Dict[str, SizingRecommendation]:
        """
        Calculate position sizes for all strategies in a portfolio.

        Args:
            strategy_configs: List of strategy config dicts with:
                - symbol: str
                - strategy_id: str
                - metrics: Optional[PerformanceMetrics]

        Returns:
            Dict mapping strategy_id to SizingRecommendation
        """
        recommendations = {}

        for config in strategy_configs:
            symbol = config['symbol']
            strategy_id = config['strategy_id']
            metrics = config.get('metrics')

            recommendation = self.get_position_size(symbol, strategy_id, metrics)
            recommendations[strategy_id] = recommendation

        # Log summary
        total_risk = sum(r.adjusted_risk_percent for r in recommendations.values())
        logger.info(
            f"Portfolio sizing complete: {len(recommendations)} strategies, "
            f"total allocation: {total_risk:.2%}"
        )

        return recommendations

    def reset_cache(self):
        """Clear all cached metrics"""
        self._performance_cache.clear()
        logger.debug("Performance cache cleared")
