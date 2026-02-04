"""
StrategyFactory Workflow Orchestrator
Complete pipeline from discovery results to production-ready strategies.

Workflow:
1. Load discovery results (Stage 4 volume_analysis or Stage 5 nnfx_candidates)
2. Convert to Strategy Factory format
3. Run backtests on all strategies
4. Filter out poor performers
5. Output production-ready portfolio

Usage:
    python execution/run_strategy_factory.py --input volume_analysis_spot_fx_tier1_H1.json --timeframe H1
    python execution/run_strategy_factory.py --input nnfx_candidates_H1.json --timeframe H1 --min-wr 0.50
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
from StrategyFactory.backtesting.engine import BacktestEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("StrategyFactory")


class StrategyFactoryWorkflow:
    """Complete workflow from discovery to production strategies"""

    def __init__(self, input_file: str, timeframe: str, output_name: str = None,
                 min_trades: int = 10, min_win_rate: float = 0.40,
                 min_sharpe: float = -10.0, max_loss: float = -500.0,
                 initial_balance: float = 10000, bars: int = 5000):
        self.input_file = Path(input_file)
        self.timeframe = timeframe
        self.output_name = output_name or self.input_file.stem

        # Filter thresholds
        self.min_trades = min_trades
        self.min_win_rate = min_win_rate
        self.min_sharpe = min_sharpe
        self.max_loss = max_loss

        # Backtest settings
        self.initial_balance = initial_balance
        self.bars = bars

        # Output paths
        self.candidates_dir = project_root / "StrategyFactory" / "candidates"
        self.portfolios_dir = project_root / "StrategyFactory" / "portfolios"
        self.reports_dir = project_root / "StrategyFactory" / "reports"

        for d in [self.candidates_dir, self.portfolios_dir, self.reports_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def run(self):
        """Execute full workflow"""
        logger.info("=" * 70)
        logger.info("STRATEGY FACTORY WORKFLOW")
        logger.info("=" * 70)
        logger.info(f"Input: {self.input_file}")
        logger.info(f"Timeframe: {self.timeframe}")
        logger.info(f"Filter: min_trades={self.min_trades}, min_wr={self.min_win_rate:.0%}, "
                   f"min_sharpe={self.min_sharpe}, max_loss=${self.max_loss}")
        logger.info("")

        # Step 1: Load and convert discovery results
        logger.info("[1/4] Loading discovery results...")
        strategies = self._load_and_convert()
        if not strategies:
            logger.error("No strategies to process")
            return None
        logger.info(f"      Loaded {len(strategies)} strategies")

        # Step 2: Run backtests
        logger.info("\n[2/4] Running backtests...")
        results = self._run_backtests(strategies)
        if not results:
            logger.error("No backtest results")
            return None
        logger.info(f"      Completed {len(results)} backtests")

        # Step 3: Filter poor performers
        logger.info("\n[3/4] Filtering poor performers...")
        filtered = self._filter_results(results, strategies)
        logger.info(f"      Kept {len(filtered)} / {len(results)} strategies")

        # Step 4: Generate outputs
        logger.info("\n[4/4] Generating outputs...")
        outputs = self._generate_outputs(filtered, results)

        # Summary
        self._print_summary(filtered, results)

        return outputs

    def _load_and_convert(self):
        """Load discovery results and convert to strategy format"""
        if not self.input_file.exists():
            # Try looking in database folder
            alt_path = project_root / "DiscoveryEngine" / "database" / self.input_file.name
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

            # Keep only best per symbol (first occurrence after sorting)
            if symbol in seen_symbols:
                continue
            seen_symbols.add(symbol)

            # Convert to DynamicNNFX format
            strategy = {
                "symbol": symbol,
                "strategy": {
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
            }
            strategies.append(strategy)

        return strategies

    def _run_backtests(self, strategies):
        """Run backtests on all strategies"""
        client = MT5Client()
        if not client.connect():
            logger.error("Failed to connect to MT5")
            return []

        results = []

        try:
            for i, strat_cfg in enumerate(strategies, 1):
                symbol = strat_cfg['symbol']
                logger.info(f"      [{i}/{len(strategies)}] {symbol}...")

                # Get price data
                price_data = client.get_price_data(symbol, self.timeframe, count=self.bars)
                if price_data is None or len(price_data) == 0:
                    logger.warning(f"          No data for {symbol}")
                    continue

                # Create and run strategy
                try:
                    strategy = DynamicNNFXStrategy(strat_cfg['strategy'])
                    engine = BacktestEngine(strategy, initial_balance=self.initial_balance,
                                         symbol=symbol, risk_pct=0.02)
                    backtest_result = engine.run(price_data)

                    # Calculate detailed metrics
                    metrics = engine.calculate_metrics()

                    result = backtest_result
                    result['metrics'] = metrics
                    result['symbol'] = symbol
                    result['strategy_config'] = strat_cfg['strategy']
                    results.append(result)

                    logger.info(f"          {metrics['total_trades']} trades, "
                               f"{metrics['win_rate']:.1%} WR, ${metrics['total_profit']:.2f}")

                except Exception as e:
                    logger.warning(f"          Error: {e}")

        finally:
            client.disconnect()

        return results

    def _filter_results(self, results, strategies):
        """Filter out poor performers"""
        filtered = []

        for result in results:
            # Skip if no metrics (e.g., 0 trades or empty dict)
            if 'metrics' not in result or not result['metrics'] or not isinstance(result['metrics'], dict) or not result['metrics']:
                continue

            m = result['metrics']

            # Apply filters
            if m['total_trades'] < self.min_trades:
                continue
            if m['win_rate'] < self.min_win_rate:
                continue
            if m['sharpe_ratio'] < self.min_sharpe:
                continue
            if m['total_profit'] < self.max_loss:
                continue

            # Find matching strategy config
            for s in strategies:
                if s['symbol'] == result['symbol']:
                    filtered.append({
                        'symbol': result['symbol'],
                        'strategy': s['strategy'],
                        'metrics': m
                    })
                    break

        # Sort by profit
        filtered.sort(key=lambda x: x['metrics']['total_profit'], reverse=True)
        return filtered

    def _generate_outputs(self, filtered, all_results):
        """Generate portfolio and report files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Production portfolio (filtered)
        portfolio = {
            "description": f"{self.output_name} - Production Portfolio",
            "timeframe": self.timeframe,
            "generated": datetime.now().isoformat(),
            "filter_criteria": {
                "min_trades": self.min_trades,
                "min_win_rate": self.min_win_rate,
                "min_sharpe": self.min_sharpe,
                "max_loss": self.max_loss
            },
            "strategies": [{"symbol": f['symbol'], "strategy": f['strategy']} for f in filtered]
        }

        portfolio_path = self.portfolios_dir / f"{self.output_name}_production.json"
        with open(portfolio_path, 'w') as f:
            json.dump(portfolio, f, indent=2)

        # Full results JSON
        results_path = self.reports_dir / f"{self.output_name}_results_{timestamp}.json"
        with open(results_path, 'w') as f:
            json.dump({
                "generated": datetime.now().isoformat(),
                "input": str(self.input_file),
                "total_tested": len(all_results),
                "total_passed": len(filtered),
                "filtered": filtered,
                "all_results": all_results
            }, f, indent=2, default=str)

        # Markdown report
        report_path = self.reports_dir / f"{self.output_name}_report_{timestamp}.md"
        self._write_report(report_path, filtered, all_results)

        return {
            "portfolio": portfolio_path,
            "results": results_path,
            "report": report_path
        }

    def _write_report(self, path, filtered, all_results):
        """Write markdown report"""
        with open(path, 'w') as f:
            f.write(f"# Strategy Factory Report: {self.output_name}\n\n")
            f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"**Timeframe:** {self.timeframe}\n\n")

            # Summary
            f.write("## Summary\n\n")
            f.write(f"| Metric | Value |\n")
            f.write(f"|--------|-------|\n")
            f.write(f"| Strategies Tested | {len(all_results)} |\n")
            f.write(f"| Strategies Passed | {len(filtered)} |\n")
            f.write(f"| Pass Rate | {len(filtered)/len(all_results)*100:.1f}% |\n")

            if filtered:
                total_profit = sum(f['metrics']['total_profit'] for f in filtered)
                avg_wr = sum(f['metrics']['win_rate'] for f in filtered) / len(filtered)
                f.write(f"| Combined Profit | ${total_profit:.2f} |\n")
                f.write(f"| Avg Win Rate | {avg_wr:.1%} |\n")
            f.write("\n")

            # Filter criteria
            f.write("## Filter Criteria\n\n")
            f.write(f"- Min Trades: {self.min_trades}\n")
            f.write(f"- Min Win Rate: {self.min_win_rate:.0%}\n")
            f.write(f"- Min Sharpe: {self.min_sharpe}\n")
            f.write(f"- Max Loss: ${self.max_loss}\n\n")

            # Passed strategies
            if filtered:
                f.write("## Production Strategies\n\n")
                f.write("| Symbol | Trigger | Confirm | Baseline | Volume | Exit | Trades | WR | Profit | Sharpe |\n")
                f.write("|--------|---------|---------|----------|--------|------|--------|-----|--------|--------|\n")

                for s in filtered:
                    cfg = s['strategy']
                    m = s['metrics']
                    trigger = cfg.get('c1', {}).get('name', 'N/A')
                    confirm = cfg.get('c2', {}).get('name', 'N/A')
                    baseline = cfg.get('baseline', {}).get('name', 'N/A')
                    volume = cfg.get('volume', {}).get('name', 'N/A')
                    exit_ind = cfg.get('exit', {}).get('name', 'Default') if cfg.get('exit') else 'Default'
                    
                    # Defensive: ensure metrics is valid before accessing
                    if not m or not isinstance(m, dict) or 'total_trades' not in m:
                        continue

                    f.write(f"| {s['symbol']} | {trigger} | {confirm} | {baseline} | "
                           f"{volume} | {exit_ind} | {m['total_trades']} | {m['win_rate']:.1%} | "
                           f"${m['total_profit']:.2f} | {m['sharpe_ratio']:.2f} |\n")

            f.write("\n---\n*Generated by StrategyFactory*\n")

    def _print_summary(self, filtered, all_results):
        """Print summary to console"""
        logger.info("\n" + "=" * 70)
        logger.info("WORKFLOW COMPLETE")
        logger.info("=" * 70)
        logger.info(f"Tested: {len(all_results)} strategies")
        logger.info(f"Passed: {len(filtered)} strategies ({len(filtered)/len(all_results)*100:.0f}%)")

        if filtered:
            total_profit = sum(f['metrics']['total_profit'] for f in filtered)
            avg_wr = sum(f['metrics']['win_rate'] for f in filtered) / len(filtered)
            logger.info(f"Combined Profit: ${total_profit:.2f}")
            logger.info(f"Avg Win Rate: {avg_wr:.1%}")

            logger.info("\nProduction Strategies:")
            for s in filtered:
                m = s['metrics']
                logger.info(f"  {s['symbol']}: {m['total_trades']} trades, "
                           f"{m['win_rate']:.1%} WR, ${m['total_profit']:.2f}")


def main():
    parser = argparse.ArgumentParser(description="StrategyFactory Workflow")
    parser.add_argument('--input', '-i', required=True, help='Discovery results file')
    parser.add_argument('--timeframe', '-t', required=True, help='Timeframe (H1, H4, D1)')
    parser.add_argument('--output', '-o', help='Output name prefix')
    parser.add_argument('--min-trades', type=int, default=10, help='Minimum trades required')
    parser.add_argument('--min-wr', type=float, default=0.40, help='Minimum win rate (0-1)')
    parser.add_argument('--min-sharpe', type=float, default=-10.0, help='Minimum Sharpe ratio')
    parser.add_argument('--max-loss', type=float, default=-500.0, help='Maximum acceptable loss')
    parser.add_argument('--balance', type=float, default=10000, help='Initial balance')
    parser.add_argument('--bars', type=int, default=5000, help='Historical bars for backtest')

    args = parser.parse_args()

    workflow = StrategyFactoryWorkflow(
        input_file=args.input,
        timeframe=args.timeframe,
        output_name=args.output,
        min_trades=args.min_trades,
        min_win_rate=args.min_wr,
        min_sharpe=args.min_sharpe,
        max_loss=args.max_loss,
        initial_balance=args.balance,
        bars=args.bars
    )

    workflow.run()


if __name__ == "__main__":
    main()
