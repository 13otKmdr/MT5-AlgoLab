"""
Portfolio Rebalancing Script
Calculates optimal strategy weights based on performance and correlation,
with optional execution of rebalancing recommendations.
"""
import sys
import json
import logging
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

# Add parent directories to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))

from StrategyFactory.risk.rebalancing_engine import (
    RebalancingEngine,
    RebalanceTrigger,
    RebalanceRecommendation
)
from StrategyFactory.risk.rebalance_logging import RebalanceLogger
from StrategyFactory.risk.correlation_analyzer import CorrelationAnalyzer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("PortfolioRebalancer")


class PortfolioRebalancer:
    """
    Orchestrates portfolio rebalancing by calculating optimal weights
    and optionally applying them to the portfolio configuration.
    """

    def __init__(
        self,
        config_path: str,
        trigger_type: str = "manual",
        dry_run: bool = True,
        output_dir: str = "output/rebalancing"
    ):
        """
        Initialize the portfolio rebalancer.

        Args:
            config_path: Path to portfolio configuration JSON file
            trigger_type: Type of rebalancing trigger (manual, scheduled, threshold)
            dry_run: If True, don't modify config file, only show recommendations
            output_dir: Directory for output reports and logs
        """
        self.config_path = Path(config_path)
        self.trigger_type = trigger_type
        self.dry_run = dry_run
        self.output_dir = Path(output_dir)

        # Load portfolio configuration
        self.config = self._load_config()

        # Initialize components
        self.rebalancing_engine = self._init_rebalancing_engine()
        self.rebalance_logger = self._init_rebalance_logger()
        self.correlation_analyzer = CorrelationAnalyzer()

        # Results storage
        self.recommendation: Optional[RebalanceRecommendation] = None

    def _load_config(self) -> dict:
        """Load portfolio configuration from JSON file"""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)

            logger.info(f"Loaded portfolio config: {config.get('description', self.config_path.stem)}")
            logger.info(f"  Strategies: {len(config.get('strategies', []))}")
            logger.info(f"  Timeframe: {config.get('timeframe', 'N/A')}")

            return config

        except Exception as e:
            logger.error(f"Failed to load config from {self.config_path}: {e}")
            raise

    def _init_rebalancing_engine(self) -> RebalancingEngine:
        """Initialize rebalancing engine with config settings"""
        rebalancing_config = self.config.get('rebalancing', {})

        return RebalancingEngine(
            min_weight_change=rebalancing_config.get('min_weight_change', 0.05),
            max_single_strategy_weight=rebalancing_config.get('max_single_strategy_weight', 0.30),
            correlation_penalty_weight=rebalancing_config.get('correlation_penalty_weight', 0.2),
            performance_weight=rebalancing_config.get('performance_weight', 0.8),
            min_trades_for_rebalance=rebalancing_config.get('min_trades_for_rebalance', 20)
        )

    def _init_rebalance_logger(self) -> RebalanceLogger:
        """Initialize rebalancing logger"""
        rebalancing_config = self.config.get('rebalancing', {})
        log_dir = rebalancing_config.get('log_dir', str(self.output_dir / 'logs'))

        return RebalanceLogger(log_dir=log_dir)

    def _get_strategy_metrics(self) -> List[Dict]:
        """
        Get performance metrics for all strategies.

        This is a placeholder implementation that returns mock metrics.
        In production, this would fetch from:
        - StrategyPerformanceDB
        - Backtest results
        - Live trading performance

        Returns:
            List of strategy dicts with performance metrics
        """
        strategies = []
        portfolio_id = self.config.get('strategy_name', 'portfolio')

        for idx, strat_cfg in enumerate(self.config.get('strategies', [])):
            strategy_id = f"{strat_cfg['symbol']}_{idx}"

            # Placeholder metrics (in production, fetch from database)
            # Using discovery metrics if available, otherwise defaults
            metrics = {
                'win_rate': strat_cfg.get('discovery_win_rate', 0.55),
                'profit_factor': 1.5,
                'total_trades': 50,
                'max_drawdown': 0.10,
                'sharpe_ratio': 1.2
            }

            strategies.append({
                'strategy_id': strategy_id,
                'symbol': strat_cfg['symbol'],
                'metrics': metrics,
                'enabled': strat_cfg.get('enabled', True),
                'portfolio_id': portfolio_id
            })

        return strategies

    def _get_current_weights(self) -> Dict[str, float]:
        """
        Get current allocation weights for strategies.

        Currently assumes equal weights. In production, this would read
        from portfolio config or actual position allocations.

        Returns:
            Dictionary mapping strategy_id to current weight
        """
        strategies = self.config.get('strategies', [])
        num_enabled = sum(1 for s in strategies if s.get('enabled', True))

        if num_enabled == 0:
            return {}

        equal_weight = 1.0 / num_enabled

        current_weights = {}
        for idx, strat_cfg in enumerate(strategies):
            if strat_cfg.get('enabled', True):
                strategy_id = f"{strat_cfg['symbol']}_{idx}"
                current_weights[strategy_id] = equal_weight

        return current_weights

    def calculate_correlation_matrix(self, strategies: List[Dict]) -> Optional[Dict]:
        """
        Calculate correlation matrix between strategies.

        This is a placeholder that returns None (no correlation data).
        In production, this would:
        - Fetch historical trade results for each strategy
        - Use CorrelationAnalyzer to calculate correlations
        - Return the correlation matrix

        Args:
            strategies: List of strategy configs

        Returns:
            Correlation matrix or None if not available
        """
        # Placeholder: No correlation data available
        # In production, would fetch trade histories and calculate:
        # return self.correlation_analyzer.calculate_correlation_matrix(trade_histories)
        logger.warning("Correlation matrix not available (placeholder implementation)")
        return None

    def run_rebalancing(self) -> RebalanceRecommendation:
        """
        Execute the rebalancing analysis.

        Returns:
            RebalanceRecommendation with optimal allocations
        """
        logger.info("="*80)
        logger.info("PORTFOLIO REBALANCING ANALYSIS")
        logger.info("="*80)

        # Log trigger
        portfolio_id = self.config.get('strategy_name', 'portfolio')
        self.rebalance_logger.log_rebalance_trigger(
            portfolio_id=portfolio_id,
            trigger_type=self.trigger_type,
            trigger_details={
                'config_file': str(self.config_path),
                'dry_run': self.dry_run
            }
        )

        try:
            # Get strategy metrics
            strategies = self._get_strategy_metrics()
            logger.info(f"\nAnalyzing {len(strategies)} strategies")

            # Get current weights
            current_weights = self._get_current_weights()
            logger.info(f"Current allocation: Equal weights ({len(current_weights)} strategies)")

            # Calculate correlation matrix (placeholder)
            correlation_matrix = self.calculate_correlation_matrix(strategies)

            # Parse trigger type
            trigger = RebalanceTrigger.MANUAL
            if self.trigger_type == "scheduled":
                trigger = RebalanceTrigger.SCHEDULED
            elif self.trigger_type == "threshold":
                trigger = RebalanceTrigger.THRESHOLD

            # Calculate optimal weights
            logger.info("\nCalculating optimal weights...")
            self.recommendation = self.rebalancing_engine.calculate_optimal_weights(
                strategies=strategies,
                correlation_matrix=correlation_matrix,
                current_weights=current_weights,
                trigger=trigger
            )

            # Log recommendation
            self.rebalance_logger.log_rebalance_recommendation(
                recommendation=self.recommendation.__dict__,
                portfolio_config=self.config
            )

            # Display summary
            self._display_summary()

            # Check if rebalancing should be executed
            should_execute = self.rebalancing_engine.should_rebalance(self.recommendation)

            if should_execute:
                logger.info("\nRebalancing RECOMMENDED")
                self._execute_rebalancing()
            else:
                logger.info("\nRebalancing NOT recommended (cost/benefit analysis)")
                self.rebalance_logger.log_rebalance_execution(
                    portfolio_id=portfolio_id,
                    executed=False,
                    executed_by="system",
                    notes="Rebalancing not recommended based on cost/benefit analysis"
                )

            return self.recommendation

        except Exception as e:
            logger.error(f"Rebalancing analysis failed: {e}")
            self.rebalance_logger.log_rebalance_error(
                portfolio_id=portfolio_id,
                error=e,
                context={'trigger_type': self.trigger_type}
            )
            raise

    def _display_summary(self):
        """Display rebalancing recommendation summary"""
        if not self.recommendation:
            return

        logger.info("\n" + "="*80)
        logger.info("REBALANCING RECOMMENDATION SUMMARY")
        logger.info("="*80)

        logger.info(f"\nTrigger: {self.recommendation.rebalance_type.value}")
        logger.info(f"Strategies: {self.recommendation.strategies_adjusted}/{self.recommendation.total_strategies} adjusted")
        logger.info(f"Estimated Cost: {self.recommendation.estimated_cost:.2%}")

        # Display allocation changes
        logger.info("\nAllocation Changes:")
        logger.info("-" * 80)

        for alloc in self.recommendation.allocations:
            if abs(alloc.weight_change) > 0.001:
                direction = "↑" if alloc.weight_change > 0 else "↓"
                logger.info(
                    f"  {direction} {alloc.strategy_id} ({alloc.symbol}): "
                    f"{alloc.current_weight:.2%} → {alloc.target_weight:.2%} "
                    f"({alloc.weight_change:+.2%})"
                )
                logger.info(f"    Rationale: {alloc.rationale}")
                logger.info(f"    Performance Score: {alloc.performance_score:.3f}")

        # Display risk metrics
        if self.recommendation.risk_metrics:
            logger.info("\nRisk Metrics:")
            logger.info("-" * 80)
            for metric, value in self.recommendation.risk_metrics.items():
                logger.info(f"  {metric}: {value}")

        # Display rationale
        if self.recommendation.rationale:
            logger.info(f"\nOverall Rationale:")
            logger.info("-" * 80)
            logger.info(self.recommendation.rationale)

        logger.info("="*80 + "\n")

    def _execute_rebalancing(self):
        """Execute rebalancing by updating portfolio config"""
        if self.dry_run:
            logger.info("DRY RUN: Configuration not modified")
            logger.info("To apply changes, run with --execute flag")

            self.rebalance_logger.log_rebalance_execution(
                portfolio_id=self.config.get('strategy_name', 'portfolio'),
                executed=False,
                executed_by="user",
                notes="Dry run mode - no changes applied"
            )

            return

        try:
            # Apply rebalancing to config
            updated_config = self.rebalancing_engine.apply_rebalancing(
                self.recommendation,
                self.config
            )

            # Backup original config
            backup_path = self._backup_config()

            # Write updated config
            with open(self.config_path, 'w') as f:
                json.dump(updated_config, f, indent=2)

            logger.info(f"Updated portfolio config written to {self.config_path}")
            logger.info(f"Original config backed up to {backup_path}")

            self.rebalance_logger.log_rebalance_execution(
                portfolio_id=self.config.get('strategy_name', 'portfolio'),
                executed=True,
                executed_by="system",
                notes=f"Updated {self.recommendation.strategies_adjusted} strategies"
            )

            # Generate report
            self._generate_report()

        except Exception as e:
            logger.error(f"Failed to execute rebalancing: {e}")
            self.rebalance_logger.log_rebalance_error(
                portfolio_id=self.config.get('strategy_name', 'portfolio'),
                error=e,
                context={'action': 'apply_rebalancing'}
            )
            raise

    def _backup_config(self) -> Path:
        """Create backup of original configuration"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{self.config_path.stem}_backup_{timestamp}.json"
        backup_path = self.config_path.parent / backup_name

        with open(backup_path, 'w') as f:
            json.dump(self.config, f, indent=2)

        return backup_path

    def _generate_report(self):
        """Generate rebalancing report in markdown format"""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.output_dir / f"rebalancing_report_{timestamp}.md"

        with open(report_file, 'w') as f:
            f.write("# Portfolio Rebalancing Report\n\n")
            f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Portfolio:** {self.config.get('description', 'N/A')}\n")
            f.write(f"**Trigger:** {self.recommendation.rebalance_type.value}\n\n")

            f.write("## Summary\n\n")
            f.write(f"- **Strategies Analyzed:** {self.recommendation.total_strategies}\n")
            f.write(f"- **Strategies Adjusted:** {self.recommendation.strategies_adjusted}\n")
            f.write(f"- **Estimated Cost:** {self.recommendation.estimated_cost:.2%}\n\n")

            f.write("## Allocation Changes\n\n")
            f.write("| Strategy | Symbol | Current | Target | Change | Score | Rationale |\n")
            f.write("|----------|--------|---------|--------|--------|-------|-----------|\n")

            for alloc in self.recommendation.allocations:
                if abs(alloc.weight_change) > 0.001:
                    f.write(
                        f"| {alloc.strategy_id} | {alloc.symbol} | "
                        f"{alloc.current_weight:.2%} | {alloc.target_weight:.2%} | "
                        f"{alloc.weight_change:+.2%} | {alloc.performance_score:.3f} | "
                        f"{alloc.rationale} |\n"
                    )

            if self.recommendation.risk_metrics:
                f.write("\n## Risk Metrics\n\n")
                for metric, value in self.recommendation.risk_metrics.items():
                    f.write(f"- **{metric}:** {value}\n")

            if self.recommendation.rationale:
                f.write(f"\n## Rationale\n\n{self.recommendation.rationale}\n")

        logger.info(f"Report generated: {report_file}")


def main():
    """Main entry point for CLI"""
    parser = argparse.ArgumentParser(
        description="Rebalance portfolio based on strategy performance and correlation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run (show recommendations only)
  python execution/rebalance_portfolio.py --config portfolio_config.json

  # Execute rebalancing
  python execution/rebalance_portfolio.py --config portfolio_config.json --execute

  # Scheduled rebalancing trigger
  python execution/rebalance_portfolio.py --config portfolio_config.json --trigger scheduled --execute

  # Custom output directory
  python execution/rebalance_portfolio.py --config portfolio_config.json --output-dir output/my_rebalance
        """
    )

    parser.add_argument(
        '--config',
        type=str,
        required=True,
        help='Path to portfolio configuration JSON file'
    )

    parser.add_argument(
        '--trigger',
        type=str,
        choices=['manual', 'scheduled', 'threshold'],
        default='manual',
        help='Type of rebalancing trigger (default: manual)'
    )

    parser.add_argument(
        '--execute',
        action='store_true',
        help='Execute rebalancing (modify config file). Default is dry-run mode.'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default='output/rebalancing',
        help='Directory for output reports and logs (default: output/rebalancing)'
    )

    parser.add_argument(
        '--export-audit',
        action='store_true',
        help='Export audit report of recent rebalancing operations'
    )

    args = parser.parse_args()

    try:
        # Create rebalancer
        rebalancer = PortfolioRebalancer(
            config_path=args.config,
            trigger_type=args.trigger,
            dry_run=not args.execute,
            output_dir=args.output_dir
        )

        # Run rebalancing analysis
        rebalancer.run_rebalancing()

        # Export audit report if requested
        if args.export_audit:
            portfolio_id = rebalancer.config.get('strategy_name', 'portfolio')
            audit_file = rebalancer.rebalance_logger.export_audit_report(
                portfolio_id=portfolio_id
            )
            logger.info(f"Audit report exported: {audit_file}")

        logger.info("\nRebalancing analysis complete")

    except Exception as e:
        logger.error(f"Rebalancing failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
