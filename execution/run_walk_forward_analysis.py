"""
Walk-Forward Analysis Orchestrator
Runs walk-forward analysis on discovered strategies to detect overfitting and validate robustness.

Workflow:
1. Load discovery results or portfolio file
2. Configure walk-forward parameters (train/test windows, step size)
3. Run walk-forward analysis on each strategy
4. Generate aggregate metrics across all windows
5. Detect performance degradation
6. Output validation report

Usage:
    python execution/run_walk_forward_analysis.py --input discovery_candidates_spot_fx_tier1_H1.json --timeframe H1
    python execution/run_walk_forward_analysis.py --input portfolio.json --train-bars 500 --test-bars 200 --step-bars 100
"""
import json
import argparse
import logging
from pathlib import Path
from datetime import datetime
import sys

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.backtesting.walk_forward import WalkForwardAnalyzer

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("WalkForwardAnalysis")


class WalkForwardWorkflow:
    """Complete workflow for walk-forward analysis of discovered strategies"""

    def __init__(
        self,
        input_file: str,
        timeframe: str,
        output_name: str = None,
        train_bars: int = 500,
        test_bars: int = 200,
        step_bars: int = 100,
        min_windows: int = 3,
        initial_balance: float = 10000,
        bars: int = 5000,
        degradation_threshold: float = 0.3
    ):
        """
        Initialize walk-forward workflow

        Args:
            input_file: Path to discovery results or portfolio file
            timeframe: Timeframe for analysis (H1, H4, D1)
            output_name: Output file name prefix
            train_bars: Training window size in bars
            test_bars: Test window size in bars
            step_bars: Step size for rolling windows
            min_windows: Minimum number of windows required
            initial_balance: Starting account balance
            bars: Total historical bars to fetch
            degradation_threshold: Threshold for degradation detection (0.3 = 30%)
        """
        self.input_file = Path(input_file)
        self.timeframe = timeframe
        self.output_name = output_name or self.input_file.stem

        # Walk-forward parameters
        self.train_bars = train_bars
        self.test_bars = test_bars
        self.step_bars = step_bars
        self.min_windows = min_windows
        self.degradation_threshold = degradation_threshold

        # Backtest settings
        self.initial_balance = initial_balance
        self.bars = bars

        # Output paths
        self.candidates_dir = project_root / "StrategyFactory" / "candidates"
        self.reports_dir = project_root / "StrategyFactory" / "reports"

        for d in [self.candidates_dir, self.reports_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def run(self):
        """Execute full walk-forward workflow"""
        logger.info("=" * 70)
        logger.info("WALK-FORWARD ANALYSIS WORKFLOW")
        logger.info("=" * 70)
        logger.info(f"Input: {self.input_file}")
        logger.info(f"Timeframe: {self.timeframe}")
        logger.info(f"Windows: train={self.train_bars}, test={self.test_bars}, "
                   f"step={self.step_bars}, min_windows={self.min_windows}")
        logger.info("")

        # Step 1: Load strategies
        logger.info("[1/5] Loading strategies...")
        strategies = self._load_strategies()
        if not strategies:
            logger.error("No strategies to process")
            return None
        logger.info(f"      Loaded {len(strategies)} strategies")

        # Step 2: Connect to MT5
        logger.info("\n[2/5] Connecting to MT5...")
        client = MT5Client()
        if not client.connect():
            logger.error("Failed to connect to MT5")
            return None
        logger.info("      Connected")

        try:
            # Step 3: Run walk-forward analysis
            logger.info("\n[3/5] Running walk-forward analysis...")
            results = self._run_walk_forward(client, strategies)
            if not results:
                logger.error("No walk-forward results")
                return None
            logger.info(f"      Completed {len(results)} analyses")

            # Step 4: Analyze results
            logger.info("\n[4/5] Analyzing results...")
            summary = self._analyze_results(results)
            logger.info(f"      Analyzed {len(results)} strategies")

            # Step 5: Generate outputs
            logger.info("\n[5/5] Generating outputs...")
            outputs = self._generate_outputs(results, summary)

            # Print summary
            self._print_summary(summary, results)

            return outputs

        finally:
            client.disconnect()

    def _load_strategies(self):
        """Load strategies from discovery results or portfolio file"""
        if not self.input_file.exists():
            # Try looking in candidates folder
            alt_path = self.candidates_dir / self.input_file.name
            if alt_path.exists():
                self.input_file = alt_path
            else:
                logger.error(f"Input file not found: {self.input_file}")
                return []

        with open(self.input_file, 'r') as f:
            data = json.load(f)

        # Handle both list and dict formats
        if isinstance(data, list):
            candidates = data
        else:
            candidates = data.get('strategies', data.get('candidates', []))

        strategies = []
        seen_symbols = set()

        for c in candidates:
            symbol = c['symbol']

            # Keep only best per symbol
            if symbol in seen_symbols:
                continue
            seen_symbols.add(symbol)

            # Convert to DynamicNNFX format if needed
            if 'strategy' in c:
                strategy_cfg = c['strategy']
            else:
                strategy_cfg = {
                    "name": "DynamicNNFX",
                    "c1": c.get('trigger', c.get('c1')),
                    "c2": c.get('confirmation', c.get('c2')),
                    "baseline": c.get('baseline'),
                    "volume": c.get('volume'),
                    "exit": c.get('exit'),
                    "atr_period": 14,
                    "atr_multiplier": 1.5,
                    "tp1_multiplier": 1.0
                }

            strategies.append({
                'symbol': symbol,
                'strategy': strategy_cfg
            })

        return strategies

    def _run_walk_forward(self, client, strategies):
        """Run walk-forward analysis on all strategies"""
        results = []

        for i, strat_cfg in enumerate(strategies, 1):
            symbol = strat_cfg['symbol']
            logger.info(f"      [{i}/{len(strategies)}] {symbol}...")

            # Get price data
            price_data = client.get_price_data(symbol, self.timeframe, count=self.bars)
            if price_data is None or len(price_data) == 0:
                logger.warning(f"          No data for {symbol}")
                continue

            # Validate data sufficiency
            analyzer = WalkForwardAnalyzer(
                train_size_bars=self.train_bars,
                test_size_bars=self.test_bars,
                step_bars=self.step_bars,
                min_windows=self.min_windows
            )

            is_sufficient, message = analyzer.validate_data_sufficiency(len(price_data))
            if not is_sufficient:
                logger.warning(f"          {message}")
                continue

            # Create strategy instance
            try:
                strategy = DynamicNNFXStrategy(strat_cfg['strategy'])

                # Run walk-forward analysis
                wf_result = analyzer.run(
                    data=price_data,
                    strategy_class=lambda **kwargs: strategy,
                    strategy_params={},
                    initial_balance=self.initial_balance
                )

                if wf_result.get('success'):
                    wf_result['symbol'] = symbol
                    wf_result['strategy_config'] = strat_cfg['strategy']
                    results.append(wf_result)

                    agg = wf_result['aggregate_metrics']
                    deg = wf_result['degradation_analysis']
                    logger.info(
                        f"          {agg['num_windows']} windows, "
                        f"${agg['avg_profit']:.2f}/window, "
                        f"{deg['trend']} trend"
                    )
                else:
                    logger.warning(f"          Analysis failed: {wf_result.get('error')}")

            except Exception as e:
                logger.warning(f"          Error: {e}")

        return results

    def _analyze_results(self, results):
        """Analyze walk-forward results across all strategies"""
        summary = {
            'total_strategies': len(results),
            'strategies_with_degradation': 0,
            'strategies_stable': 0,
            'strategies_improving': 0,
            'avg_windows': 0,
            'avg_profitable_window_pct': 0.0,
            'robust_strategies': []
        }

        total_windows = 0
        total_profitable_pct = 0.0

        for result in results:
            agg = result['aggregate_metrics']
            deg = result['degradation_analysis']

            total_windows += agg['num_windows']
            total_profitable_pct += agg['profitable_window_pct']

            # Classify trend
            if deg['has_degradation']:
                summary['strategies_with_degradation'] += 1
            elif deg['trend'] == 'improving':
                summary['strategies_improving'] += 1
            else:
                summary['strategies_stable'] += 1

            # Identify robust strategies (stable or improving, good profitability)
            is_robust = (
                not deg['has_degradation'] and
                agg['profitable_window_pct'] >= 0.5 and
                agg['num_windows'] >= self.min_windows
            )

            if is_robust:
                summary['robust_strategies'].append({
                    'symbol': result['symbol'],
                    'strategy': result['strategy_config'],
                    'aggregate_metrics': agg,
                    'degradation_analysis': deg
                })

        # Calculate averages
        if len(results) > 0:
            summary['avg_windows'] = total_windows / len(results)
            summary['avg_profitable_window_pct'] = total_profitable_pct / len(results)

        return summary

    def _generate_outputs(self, results, summary):
        """Generate output files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Full results JSON
        results_path = self.reports_dir / f"walk_forward_{self.output_name}_{timestamp}.json"
        with open(results_path, 'w') as f:
            json.dump({
                "generated": datetime.now().isoformat(),
                "input": str(self.input_file),
                "timeframe": self.timeframe,
                "parameters": {
                    "train_bars": self.train_bars,
                    "test_bars": self.test_bars,
                    "step_bars": self.step_bars,
                    "min_windows": self.min_windows,
                    "degradation_threshold": self.degradation_threshold
                },
                "summary": summary,
                "results": results
            }, f, indent=2, default=str)

        # Markdown report
        report_path = self.reports_dir / f"walk_forward_{self.output_name}_{timestamp}.md"
        self._write_report(report_path, summary, results)

        # Robust strategies portfolio
        if summary['robust_strategies']:
            robust_path = self.reports_dir / f"robust_strategies_{self.output_name}_{timestamp}.json"
            with open(robust_path, 'w') as f:
                json.dump({
                    "description": f"Robust strategies from walk-forward analysis",
                    "timeframe": self.timeframe,
                    "generated": datetime.now().isoformat(),
                    "criteria": {
                        "no_degradation": True,
                        "min_profitable_windows": 0.5,
                        "min_windows": self.min_windows
                    },
                    "strategies": summary['robust_strategies']
                }, f, indent=2, default=str)
        else:
            robust_path = None

        return {
            "results": results_path,
            "report": report_path,
            "robust_strategies": robust_path
        }

    def _write_report(self, path, summary, results):
        """Write markdown report"""
        with open(path, 'w') as f:
            f.write(f"# Walk-Forward Analysis Report: {self.output_name}\n\n")
            f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"**Timeframe:** {self.timeframe}\n\n")
            f.write(f"**Parameters:**\n")
            f.write(f"- Train Window: {self.train_bars} bars\n")
            f.write(f"- Test Window: {self.test_bars} bars\n")
            f.write(f"- Step Size: {self.step_bars} bars\n")
            f.write(f"- Min Windows: {self.min_windows}\n\n")

            # Summary
            f.write("## Summary\n\n")
            f.write(f"| Metric | Value |\n")
            f.write(f"|--------|-------|\n")
            f.write(f"| Strategies Analyzed | {summary['total_strategies']} |\n")
            f.write(f"| Robust Strategies | {len(summary['robust_strategies'])} |\n")
            f.write(f"| Degraded Performance | {summary['strategies_with_degradation']} |\n")
            f.write(f"| Stable Performance | {summary['strategies_stable']} |\n")
            f.write(f"| Improving Performance | {summary['strategies_improving']} |\n")
            f.write(f"| Avg Windows/Strategy | {summary['avg_windows']:.1f} |\n")
            f.write(f"| Avg Profitable Windows | {summary['avg_profitable_window_pct']:.1%} |\n")
            f.write("\n")

            # Robust strategies
            if summary['robust_strategies']:
                f.write("## Robust Strategies\n\n")
                f.write("Strategies that passed walk-forward validation:\n\n")
                f.write("| Symbol | Windows | Avg Profit | Profitable % | Trend |\n")
                f.write("|--------|---------|------------|--------------|-------|\n")

                for s in summary['robust_strategies']:
                    agg = s['aggregate_metrics']
                    deg = s['degradation_analysis']
                    f.write(
                        f"| {s['symbol']} | {agg['num_windows']} | "
                        f"${agg['avg_profit']:.2f} | {agg['profitable_window_pct']:.1%} | "
                        f"{deg['trend']} |\n"
                    )
                f.write("\n")

            # All strategies detail
            f.write("## All Strategies\n\n")
            for result in results:
                symbol = result['symbol']
                agg = result['aggregate_metrics']
                deg = result['degradation_analysis']

                f.write(f"### {symbol}\n\n")
                f.write(f"**Trend:** {deg['trend'].upper()}\n\n")

                if deg['has_degradation']:
                    f.write(f"⚠️ **{deg['message']}**\n\n")
                else:
                    f.write(f"✓ {deg['message']}\n\n")

                f.write(f"**Metrics ({agg['num_windows']} windows):**\n")
                f.write(f"- Total Profit: ${agg['total_profit']:.2f}\n")
                f.write(f"- Avg Profit: ${agg['avg_profit']:.2f} ± ${agg['std_profit']:.2f}\n")
                f.write(f"- Avg Win Rate: {agg['avg_win_rate']:.2%} ± {agg['std_win_rate']:.2%}\n")
                f.write(f"- Profitable Windows: {agg['profitable_windows']}/{agg['num_windows']} "
                       f"({agg['profitable_window_pct']:.1%})\n")
                f.write(f"- Best Window: ${agg['best_window_profit']:.2f}\n")
                f.write(f"- Worst Window: ${agg['worst_window_profit']:.2f}\n\n")

            f.write("\n---\n*Generated by Walk-Forward Analysis*\n")

    def _print_summary(self, summary, results):
        """Print summary to console"""
        logger.info("\n" + "=" * 70)
        logger.info("WALK-FORWARD ANALYSIS COMPLETE")
        logger.info("=" * 70)
        logger.info(f"Strategies Analyzed: {summary['total_strategies']}")
        logger.info(f"Robust Strategies: {len(summary['robust_strategies'])}")
        logger.info(f"Performance Degradation: {summary['strategies_with_degradation']}")
        logger.info(f"Stable: {summary['strategies_stable']}")
        logger.info(f"Improving: {summary['strategies_improving']}")
        logger.info(f"Avg Windows/Strategy: {summary['avg_windows']:.1f}")
        logger.info(f"Avg Profitable Windows: {summary['avg_profitable_window_pct']:.1%}")

        if summary['robust_strategies']:
            logger.info("\nRobust Strategies:")
            for s in summary['robust_strategies']:
                agg = s['aggregate_metrics']
                logger.info(
                    f"  {s['symbol']}: {agg['num_windows']} windows, "
                    f"${agg['avg_profit']:.2f}/window, "
                    f"{agg['profitable_window_pct']:.1%} profitable"
                )


def main():
    parser = argparse.ArgumentParser(
        description="Run walk-forward analysis on discovered strategies"
    )
    parser.add_argument(
        '--input', '-i',
        required=True,
        help='Discovery results or portfolio file'
    )
    parser.add_argument(
        '--timeframe', '-t',
        required=True,
        help='Timeframe (H1, H4, D1)'
    )
    parser.add_argument(
        '--output', '-o',
        help='Output name prefix'
    )
    parser.add_argument(
        '--train-bars',
        type=int,
        default=500,
        help='Training window size in bars'
    )
    parser.add_argument(
        '--test-bars',
        type=int,
        default=200,
        help='Test window size in bars'
    )
    parser.add_argument(
        '--step-bars',
        type=int,
        default=100,
        help='Step size for rolling windows'
    )
    parser.add_argument(
        '--min-windows',
        type=int,
        default=3,
        help='Minimum number of windows required'
    )
    parser.add_argument(
        '--balance',
        type=float,
        default=10000,
        help='Initial account balance'
    )
    parser.add_argument(
        '--bars',
        type=int,
        default=5000,
        help='Total historical bars to fetch'
    )
    parser.add_argument(
        '--degradation-threshold',
        type=float,
        default=0.3,
        help='Degradation detection threshold (0.3 = 30%%)'
    )

    args = parser.parse_args()

    workflow = WalkForwardWorkflow(
        input_file=args.input,
        timeframe=args.timeframe,
        output_name=args.output,
        train_bars=args.train_bars,
        test_bars=args.test_bars,
        step_bars=args.step_bars,
        min_windows=args.min_windows,
        initial_balance=args.balance,
        bars=args.bars,
        degradation_threshold=args.degradation_threshold
    )

    workflow.run()


if __name__ == "__main__":
    main()
