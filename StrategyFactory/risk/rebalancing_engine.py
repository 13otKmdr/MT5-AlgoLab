"""
Portfolio Rebalancing Engine
Calculates optimal strategy weights based on performance, correlation, and risk constraints
"""
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class RebalanceTrigger(Enum):
    """Rebalancing trigger types"""
    SCHEDULED = "scheduled"  # Time-based (weekly, monthly)
    THRESHOLD = "threshold"  # Performance threshold breached
    MANUAL = "manual"  # User-initiated
    CORRELATION_SHIFT = "correlation_shift"  # Correlation changes detected


@dataclass
class StrategyAllocation:
    """Target allocation for a single strategy"""
    strategy_id: str
    symbol: str
    current_weight: float  # Current allocation weight (0.0 to 1.0)
    target_weight: float  # Target allocation weight (0.0 to 1.0)
    weight_change: float  # Change in weight
    performance_score: float  # Composite performance score
    rationale: str  # Explanation of weight change


@dataclass
class RebalanceRecommendation:
    """Complete rebalancing recommendation for a portfolio"""
    portfolio_id: str
    rebalance_type: RebalanceTrigger
    timestamp: str
    total_strategies: int
    strategies_adjusted: int
    allocations: List[StrategyAllocation] = field(default_factory=list)
    correlation_adjustments: Dict[str, float] = field(default_factory=dict)
    risk_metrics: Dict[str, float] = field(default_factory=dict)
    rationale: str = ""
    estimated_cost: float = 0.0  # Estimated transaction cost as % of portfolio

    def get_summary(self) -> str:
        """Get human-readable summary of rebalancing recommendation"""
        lines = [
            f"Rebalancing Recommendation for {self.portfolio_id}",
            f"Trigger: {self.rebalance_type.value}",
            f"Strategies: {self.strategies_adjusted}/{self.total_strategies} adjusted",
            f"Estimated cost: {self.estimated_cost:.2%}",
            "",
            "Allocation Changes:"
        ]

        for alloc in self.allocations:
            if abs(alloc.weight_change) > 0.001:  # Only show significant changes
                direction = "↑" if alloc.weight_change > 0 else "↓"
                lines.append(
                    f"  {direction} {alloc.strategy_id} ({alloc.symbol}): "
                    f"{alloc.current_weight:.2%} → {alloc.target_weight:.2%} "
                    f"({alloc.weight_change:+.2%})"
                )

        if self.rationale:
            lines.extend(["", "Rationale:", self.rationale])

        return "\n".join(lines)


class RebalancingEngine:
    """
    Calculates optimal portfolio weights for rebalancing.

    Considers:
    1. Strategy performance (win rate, profit factor, drawdown)
    2. Correlation between strategies (concentration risk)
    3. Risk constraints (max allocation per strategy/sector)
    4. Transaction costs (minimize unnecessary changes)
    """

    def __init__(
        self,
        min_weight_change: float = 0.05,  # 5% minimum change to trigger rebalance
        max_single_strategy_weight: float = 0.30,  # Max 30% in one strategy
        correlation_penalty_weight: float = 0.2,  # Weight for correlation in scoring
        performance_weight: float = 0.8,  # Weight for performance in scoring
        min_trades_for_rebalance: int = 20  # Minimum trades before adjusting
    ):
        """
        Initialize the rebalancing engine.

        Args:
            min_weight_change: Minimum weight change to consider rebalancing (0.05 = 5%)
            max_single_strategy_weight: Maximum allocation to any single strategy
            correlation_penalty_weight: Weight for correlation penalty in optimization (0.0 to 1.0)
            performance_weight: Weight for performance score in optimization (0.0 to 1.0)
            min_trades_for_rebalance: Minimum trades before including strategy in optimization
        """
        self.min_weight_change = min_weight_change
        self.max_single_weight = max_single_strategy_weight
        self.correlation_weight = correlation_penalty_weight
        self.performance_weight = performance_weight
        self.min_trades = min_trades_for_rebalance

        # Validate weights sum to 1.0
        if abs(correlation_penalty_weight + performance_weight - 1.0) > 0.01:
            logger.warning(
                f"Correlation and performance weights should sum to 1.0, "
                f"got {correlation_penalty_weight + performance_weight:.2f}. Normalizing."
            )
            total = correlation_penalty_weight + performance_weight
            self.correlation_weight = correlation_penalty_weight / total
            self.performance_weight = performance_weight / total

    def calculate_optimal_weights(
        self,
        strategies: List[Dict],
        correlation_matrix: Optional[Dict[Tuple[str, str], float]] = None,
        current_weights: Optional[Dict[str, float]] = None,
        trigger: RebalanceTrigger = RebalanceTrigger.SCHEDULED
    ) -> RebalanceRecommendation:
        """
        Calculate optimal portfolio weights based on performance and correlation.

        Args:
            strategies: List of strategy dicts with keys:
                - strategy_id (str): Unique identifier
                - symbol (str): Trading symbol
                - metrics (dict): Performance metrics:
                    - win_rate (float): Win rate (0.0 to 1.0)
                    - profit_factor (float): Profit factor
                    - total_trades (int): Number of trades
                    - max_drawdown (float): Maximum drawdown
                    - sharpe_ratio (float, optional): Sharpe ratio
                - enabled (bool): Whether strategy is active
            correlation_matrix: Correlation matrix from CorrelationAnalyzer.
                Maps (strategy_id_1, strategy_id_2) to correlation coefficient.
            current_weights: Current allocation weights (strategy_id -> weight).
                If None, assumes equal weights.
            trigger: Type of rebalancing trigger

        Returns:
            RebalanceRecommendation with optimal allocations
        """
        try:
            portfolio_id = strategies[0].get('portfolio_id', 'unknown') if strategies else 'unknown'
            timestamp = datetime.now().isoformat()

            # Filter enabled strategies with sufficient data
            valid_strategies = [
                s for s in strategies
                if s.get('enabled', True) and
                s.get('metrics', {}).get('total_trades', 0) >= self.min_trades
            ]

            if not valid_strategies:
                logger.warning("No valid strategies found for rebalancing")
                return RebalanceRecommendation(
                    portfolio_id=portfolio_id,
                    rebalance_type=trigger,
                    timestamp=timestamp,
                    total_strategies=len(strategies),
                    strategies_adjusted=0,
                    rationale="No strategies with sufficient data for rebalancing"
                )

            # Calculate performance scores
            performance_scores = self._calculate_performance_scores(valid_strategies)

            # Calculate correlation adjustments if matrix provided
            correlation_adjustments = {}
            if correlation_matrix:
                correlation_adjustments = self._calculate_correlation_adjustments(
                    valid_strategies,
                    correlation_matrix,
                    performance_scores
                )

            # Calculate optimal weights
            target_weights = self._optimize_weights(
                valid_strategies,
                performance_scores,
                correlation_adjustments,
                current_weights
            )

            # Build allocation list
            allocations = []
            strategies_adjusted = 0

            for strategy in strategies:
                strategy_id = strategy['strategy_id']
                symbol = strategy['symbol']

                # Get current weight (default to equal if not provided)
                if current_weights:
                    current_weight = current_weights.get(strategy_id, 0.0)
                else:
                    current_weight = 1.0 / len(strategies) if strategy.get('enabled', True) else 0.0

                # Get target weight
                target_weight = target_weights.get(strategy_id, current_weight)

                # Calculate change
                weight_change = target_weight - current_weight

                # Build allocation
                perf_score = performance_scores.get(strategy_id, 0.0)
                rationale = self._generate_allocation_rationale(
                    strategy,
                    perf_score,
                    correlation_adjustments.get(strategy_id, 0.0),
                    current_weight,
                    target_weight
                )

                allocation = StrategyAllocation(
                    strategy_id=strategy_id,
                    symbol=symbol,
                    current_weight=current_weight,
                    target_weight=target_weight,
                    weight_change=weight_change,
                    performance_score=perf_score,
                    rationale=rationale
                )
                allocations.append(allocation)

                # Count significant adjustments
                if abs(weight_change) >= self.min_weight_change:
                    strategies_adjusted += 1

            # Calculate portfolio risk metrics
            risk_metrics = self._calculate_portfolio_risk_metrics(
                allocations,
                correlation_matrix
            )

            # Generate overall rationale
            overall_rationale = self._generate_overall_rationale(
                trigger,
                allocations,
                correlation_adjustments,
                risk_metrics
            )

            # Estimate transaction cost
            estimated_cost = sum(
                abs(alloc.weight_change) for alloc in allocations
            ) * 0.001  # Assume 0.1% transaction cost per 1% traded

            recommendation = RebalanceRecommendation(
                portfolio_id=portfolio_id,
                rebalance_type=trigger,
                timestamp=timestamp,
                total_strategies=len(strategies),
                strategies_adjusted=strategies_adjusted,
                allocations=allocations,
                correlation_adjustments=correlation_adjustments,
                risk_metrics=risk_metrics,
                rationale=overall_rationale,
                estimated_cost=estimated_cost
            )

            logger.info(
                f"Calculated optimal weights for {len(valid_strategies)} strategies, "
                f"{strategies_adjusted} require adjustment"
            )

            return recommendation

        except Exception as e:
            logger.error(f"Failed to calculate optimal weights: {e}")
            raise

    def _calculate_performance_scores(self, strategies: List[Dict]) -> Dict[str, float]:
        """
        Calculate composite performance scores for strategies.

        Args:
            strategies: List of strategy configs with metrics

        Returns:
            Dictionary mapping strategy_id to performance score
        """
        scores = {}

        for strategy in strategies:
            strategy_id = strategy['strategy_id']
            metrics = strategy.get('metrics', {})

            # Extract metrics with defaults
            win_rate = metrics.get('win_rate', 0.5)
            profit_factor = metrics.get('profit_factor', 1.0)
            sharpe_ratio = metrics.get('sharpe_ratio', 0.0)
            max_drawdown = metrics.get('max_drawdown', 0.0)
            total_trades = metrics.get('total_trades', 0)

            # Normalize metrics to 0-1 scale
            # Win rate: 0.5 = breakeven, 1.0 = perfect
            win_score = max(0.0, (win_rate - 0.5) * 2)

            # Profit factor: 1.0 = breakeven, 2.0+ = excellent
            if profit_factor > 1.0:
                profit_score = min((profit_factor - 1.0) / 2.0, 1.0)
            else:
                profit_score = max(0.0, profit_factor - 1.0) * 2  # Negative for PF < 1.0

            # Sharpe ratio: 1.0 = good, 2.0+ = excellent
            sharpe_score = min(max(sharpe_ratio / 2.0, 0.0), 1.0)

            # Drawdown penalty: 0% = no penalty, 20%+ = max penalty
            drawdown_penalty = min(max_drawdown / 0.20, 1.0)

            # Composite score
            # Performance score: 60% win rate, 30% profit factor, 10% sharpe, minus drawdown
            performance_score = (
                win_score * 0.6 +
                profit_score * 0.3 +
                sharpe_score * 0.1 -
                drawdown_penalty * 0.2
            )

            # Trade count confidence adjustment
            confidence = min(total_trades / self.min_trades, 1.0)
            final_score = performance_score * confidence

            scores[strategy_id] = max(final_score, -1.0)  # Floor at -1.0

            logger.debug(
                f"Performance score for {strategy_id}: {final_score:.3f} "
                f"(WR={win_rate:.2%}, PF={profit_factor:.2f}, SR={sharpe_ratio:.2f}, DD={max_drawdown:.2%})"
            )

        return scores

    def _calculate_correlation_adjustments(
        self,
        strategies: List[Dict],
        correlation_matrix: Dict[Tuple[str, str], float],
        performance_scores: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Calculate correlation-based weight adjustments.

        Strategies that are highly correlated with similar high-performing
        strategies get their weights reduced to manage concentration risk.

        Args:
            strategies: List of strategy configs
            correlation_matrix: Correlation matrix
            performance_scores: Performance scores by strategy_id

        Returns:
            Dictionary mapping strategy_id to correlation adjustment factor
            (positive = increase weight, negative = decrease weight)
        """
        adjustments = {}

        for strategy in strategies:
            strategy_id = strategy['strategy_id']

            # Find highly correlated strategies
            correlated_strategies = []
            for (strat_a, strat_b), corr in correlation_matrix.items():
                if strat_a == strategy_id and strat_b != strategy_id:
                    # Only care about strategies with data
                    if strat_b in performance_scores:
                        correlated_strategies.append((strat_b, corr))

            if not correlated_strategies:
                adjustments[strategy_id] = 0.0
                continue

            # Calculate average correlation with high-performing strategies
            high_perf_corr_sum = 0.0
            high_perf_count = 0

            for other_id, corr in correlated_strategies:
                # Only penalize correlation with high-performing strategies
                if performance_scores.get(other_id, 0.0) > 0.3 and abs(corr) > 0.7:
                    high_perf_corr_sum += abs(corr)
                    high_perf_count += 1

            if high_perf_count > 0:
                # Reduce weight for strategies correlated with other high performers
                avg_corr = high_perf_corr_sum / high_perf_count
                adjustment = -avg_corr * 0.3  # Max 30% reduction for full correlation
                adjustments[strategy_id] = adjustment

                logger.debug(
                    f"Correlation adjustment for {strategy_id}: {adjustment:.3f} "
                    f"(avg corr with high performers: {avg_corr:.3f})"
                )
            else:
                adjustments[strategy_id] = 0.0

        return adjustments

    def _optimize_weights(
        self,
        strategies: List[Dict],
        performance_scores: Dict[str, float],
        correlation_adjustments: Dict[str, float],
        current_weights: Optional[Dict[str, float]] = None
    ) -> Dict[str, float]:
        """
        Optimize portfolio weights using performance and correlation data.

        Uses a simplified mean-variance approach:
        1. Calculate raw weights from performance scores
        2. Apply correlation penalties
        3. Enforce constraints (max weight, min weight)
        4. Normalize to sum to 1.0

        Args:
            strategies: List of strategy configs
            performance_scores: Performance scores by strategy_id
            correlation_adjustments: Correlation adjustments by strategy_id
            current_weights: Current weights (for minimizing changes)

        Returns:
            Dictionary mapping strategy_id to target weight
        """
        # Step 1: Calculate raw scores (performance + correlation adjustment)
        raw_scores = {}
        for strategy in strategies:
            strategy_id = strategy['strategy_id']
            perf_score = performance_scores.get(strategy_id, 0.0)
            corr_adj = correlation_adjustments.get(strategy_id, 0.0)

            # Combined score: performance weighted, correlation adjustment weighted
            combined_score = (
                perf_score * self.performance_weight +
                corr_adj * self.correlation_weight
            )

            # Shift to positive range (add 1.0 so minimum is 0.0)
            raw_scores[strategy_id] = max(combined_score + 1.0, 0.1)

        # Step 2: Calculate initial weights (proportional to scores)
        total_score = sum(raw_scores.values())
        initial_weights = {
            strat_id: score / total_score
            for strat_id, score in raw_scores.items()
        }

        # Step 3: Apply constraints
        constrained_weights = {}
        for strategy_id, weight in initial_weights.items():
            # Enforce maximum weight
            constrained_weight = min(weight, self.max_single_weight)

            # Enforce minimum weight (1% for active strategies)
            constrained_weight = max(constrained_weight, 0.01)

            constrained_weights[strategy_id] = constrained_weight

        # Step 4: Re-normalize to sum to 1.0
        total_constrained = sum(constrained_weights.values())
        final_weights = {
            strat_id: w / total_constrained
            for strat_id, w in constrained_weights.items()
        }

        # Step 5: Blend with current weights to minimize transaction costs
        if current_weights:
            for strategy_id in final_weights:
                current = current_weights.get(strategy_id, 0.0)
                target = final_weights[strategy_id]

                # If change is small, keep current weight (reduce churning)
                if abs(target - current) < self.min_weight_change:
                    final_weights[strategy_id] = current

            # Re-normalize again after blending
            total = sum(final_weights.values())
            if total > 0:
                final_weights = {
                    strat_id: w / total
                    for strat_id, w in final_weights.items()
                }

        return final_weights

    def _calculate_portfolio_risk_metrics(
        self,
        allocations: List[StrategyAllocation],
        correlation_matrix: Optional[Dict[Tuple[str, str], float]] = None
    ) -> Dict[str, float]:
        """
        Calculate portfolio-level risk metrics.

        Args:
            allocations: Strategy allocations
            correlation_matrix: Correlation matrix (optional)

        Returns:
            Dictionary with risk metrics
        """
        # Extract target weights
        weights = {alloc.strategy_id: alloc.target_weight for alloc in allocations}

        # Calculate concentration (Herfindahl-Hirschman Index)
        hhi = sum(w ** 2 for w in weights.values())

        # Calculate effective number of strategies
        effective_n = 1.0 / hhi if hhi > 0 else 0.0

        # Calculate average correlation if matrix provided
        avg_correlation = 0.0
        if correlation_matrix:
            correlations = []
            for (strat_a, strat_b), corr in correlation_matrix.items():
                if strat_a != strat_b and strat_a in weights and strat_b in weights:
                    correlations.append(abs(corr))

            if correlations:
                import statistics
                avg_correlation = statistics.mean(correlations)

        metrics = {
            "herfindahl_index": round(hhi, 4),
            "effective_strategies": round(effective_n, 2),
            "max_single_weight": round(max(weights.values()) if weights else 0.0, 4),
            "min_single_weight": round(min(weights.values()) if weights else 0.0, 4),
            "avg_correlation": round(avg_correlation, 3)
        }

        return metrics

    def _generate_allocation_rationale(
        self,
        strategy: Dict,
        performance_score: float,
        correlation_adjustment: float,
        current_weight: float,
        target_weight: float
    ) -> str:
        """Generate rationale for individual strategy allocation"""
        parts = []

        # Performance description
        if performance_score >= 0.6:
            perf_desc = "Excellent performance"
        elif performance_score >= 0.3:
            perf_desc = "Good performance"
        elif performance_score >= 0.0:
            perf_desc = "Moderate performance"
        else:
            perf_desc = "Underperforming"

        parts.append(f"{perf_desc} (score: {performance_score:.2f})")

        # Correlation adjustment
        if abs(correlation_adjustment) > 0.1:
            if correlation_adjustment < 0:
                parts.append(f"High correlation with other strategies reduces allocation")
            else:
                parts.append(f"Low correlation provides diversification benefit")

        # Weight change
        change = target_weight - current_weight
        if abs(change) >= 0.01:
            direction = "increased" if change > 0 else "decreased"
            parts.append(f"Weight {direction} from {current_weight:.1%} to {target_weight:.1%}")

        return " | ".join(parts)

    def _generate_overall_rationale(
        self,
        trigger: RebalanceTrigger,
        allocations: List[StrategyAllocation],
        correlation_adjustments: Dict[str, float],
        risk_metrics: Dict[str, float]
    ) -> str:
        """Generate overall rationale for rebalancing recommendation"""
        parts = []

        # Trigger
        parts.append(f"Rebalancing trigger: {trigger.value}")

        # Portfolio risk
        hhi = risk_metrics.get("herfindahl_index", 0.0)
        if hhi > 0.25:
            parts.append("Portfolio concentration is high, weights adjusted for diversification")
        elif hhi < 0.10:
            parts.append("Portfolio is well-diversified")

        # Correlation
        avg_corr = risk_metrics.get("avg_correlation", 0.0)
        if avg_corr > 0.6:
            parts.append(f"High average correlation ({avg_corr:.2f}) increases portfolio risk")

        # Allocations
        increased = sum(1 for a in allocations if a.weight_change > 0.01)
        decreased = sum(1 for a in allocations if a.weight_change < -0.01)

        if increased > 0 or decreased > 0:
            parts.append(f"Adjusting {increased} strategies up, {decreased} down")

        return ". ".join(parts) + "."

    def should_rebalance(
        self,
        recommendation: RebalanceRecommendation
    ) -> bool:
        """
        Determine if rebalancing should be executed based on recommendation.

        Args:
            recommendation: Rebalancing recommendation

        Returns:
            True if rebalancing should proceed
        """
        # Must have strategies to adjust
        if recommendation.strategies_adjusted == 0:
            logger.info("Rebalancing not needed: no strategies require adjustment")
            return False

        # Cost-benefit analysis
        if recommendation.estimated_cost > 0.02:  # 2% cost threshold
            logger.warning(
                f"Rebalancing cost too high: {recommendation.estimated_cost:.2%} > 2%"
            )
            return False

        # Risk assessment
        hhi = recommendation.risk_metrics.get("herfindahl_index", 0.0)
        if hhi > 0.40:  # Too concentrated
            logger.warning(
                f"Rebalancing would result in excessive concentration: HHI={hhi:.2f}"
            )
            return False

        return True

    def apply_rebalancing(
        self,
        recommendation: RebalanceRecommendation,
        portfolio_config: Dict
    ) -> Dict:
        """
        Apply rebalancing recommendations to portfolio configuration.

        Args:
            recommendation: Rebalancing recommendation
            portfolio_config: Original portfolio configuration

        Returns:
            Updated portfolio configuration
        """
        import copy

        updated_config = copy.deepcopy(portfolio_config)

        # Update strategy weights
        strategies = updated_config.get('strategies', [])
        strategy_map = {s['strategy_id']: s for s in strategies}

        for allocation in recommendation.allocations:
            strategy_id = allocation.strategy_id

            if strategy_id in strategy_map:
                # Update weight
                strategy_map[strategy_id]['weight'] = allocation.target_weight

                # Update enabled status based on weight
                strategy_map[strategy_id]['enabled'] = allocation.target_weight > 0.001

        logger.info(
            f"Applied rebalancing to {len(recommendation.allocations)} strategies "
            f"in portfolio {recommendation.portfolio_id}"
        )

        return updated_config
