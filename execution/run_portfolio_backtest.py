"""
Run Portfolio Backtest
Execute backtesting for a specific portfolio file.
"""
import sys
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime

# Add parent directories to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.backtesting.engine import BacktestEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PortfolioBacktest")


def run_portfolio_backtest(portfolio_file: str, initial_balance: float = 10000, 
                           bars: int = 5000, risk_pct: float = 0.02):
    """
    Run backtest on all strategies in a portfolio.

    Args:
        portfolio_file: Path to portfolio JSON file
        initial_balance: Starting account balance
        bars: Number of historical bars to fetch
        risk_pct: Risk percentage per trade (default 2%)
    """
    portfolio_path = Path(portfolio_file)

    if not portfolio_path.exists():
        logger.error(f"Portfolio file not found: {portfolio_file}")
        return None

    with open(portfolio_path, 'r') as f:
        config = json.load(f)

    description = config.get('description', portfolio_path.stem)
    timeframe = config.get('timeframe', 'H1')
    strategies = config.get('strategies', [])

    logger.info("=" * 80)
    logger.info(f"PORTFOLIO BACKTEST: {description}")
    logger.info(f"Timeframe: {timeframe} | Strategies: {len(strategies)} | Bars: {bars} | Risk: {risk_pct*100:.1f}%")
    logger.info("=" * 80)

    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5. Ensure terminal is running.")
        return None

    results = []

    try:
        for i, strat_cfg in enumerate(strategies, 1):
            symbol = strat_cfg['symbol']
            logger.info(f"\n[{i}/{len(strategies)}] Backtesting {symbol}...")

            # Fetch price data
            price_data = client.get_price_data(symbol, timeframe, count=bars)

            if price_data is None or len(price_data) == 0:
                logger.warning(f"  No data for {symbol} - skipping")
                continue

            logger.info(f"  Loaded {len(price_data)} bars")

            # Create strategy
            strategy = DynamicNNFXStrategy(strat_cfg['strategy'])

            # Run backtest with risk-based position sizing
            engine = BacktestEngine(strategy, initial_balance=initial_balance, 
                                   symbol=symbol, risk_pct=risk_pct)
            result = engine.run(price_data)

            # Calculate performance metrics
            metrics = engine.calculate_metrics()
            result['metrics'] = metrics

            # Add context
            result['symbol'] = symbol
            result['timeframe'] = timeframe
            result['strategy_name'] = strategy.get_strategy_info()['name']
            result['strategy_config'] = strat_cfg['strategy']

            results.append(result)

            # Log metrics
            logger.info(f"  -> Trades: {metrics['total_trades']}, Win Rate: {metrics['win_rate']:.1%}, "
                       f"Profit: ${metrics['total_profit']:.2f}, Sharpe: {metrics['sharpe_ratio']:.2f}")

    finally:
        client.disconnect()

    # Generate report
    if results:
        report_path = generate_report(results, portfolio_path.stem, timeframe)
        logger.info(f"\nReport saved to: {report_path}")

    return results


def generate_report(results: list, portfolio_name: str, timeframe: str) -> Path:
    """Generate markdown report of backtest results."""
    report_dir = project_root / "StrategyFactory" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = report_dir / f"{portfolio_name}_backtest_{timestamp}.md"

    total_profit = sum(r['metrics']['total_profit'] for r in results)
    total_trades = sum(r['metrics']['total_trades'] for r in results)
    avg_win_rate = sum(r['metrics']['win_rate'] for r in results) / len(results) if results else 0
    avg_sharpe = sum(r['metrics']['sharpe_ratio'] for r in results) / len(results) if results else 0

    with open(report_file, 'w') as f:
        f.write(f"# Backtest Report: {portfolio_name}\n\n")
        f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**Timeframe:** {timeframe}\n\n")
        f.write(f"**Strategies Tested:** {len(results)}\n\n")

        f.write("## Aggregate Performance\n\n")
        f.write(f"| Metric | Value |\n")
        f.write(f"|--------|-------|\n")
        f.write(f"| Total Profit | ${total_profit:.2f} |\n")
        f.write(f"| Total Trades | {total_trades} |\n")
        f.write(f"| Avg Win Rate | {avg_win_rate:.1%} |\n")
        f.write(f"| Avg Sharpe | {avg_sharpe:.2f} |\n")
        f.write("\n")

        f.write("## Strategy Performance\n\n")
        f.write("| Symbol | Trigger | Confirm | Trades | Win Rate | Profit | Sharpe |\n")
        f.write("|--------|---------|---------|--------|----------|--------|--------|\n")

        for r in sorted(results, key=lambda x: x['metrics']['total_profit'], reverse=True):
            m = r['metrics']
            cfg = r['strategy_config']
            trigger = cfg.get('c1', {}).get('name', 'Unknown')
            confirm = cfg.get('c2', {}).get('name', 'Unknown')
            f.write(f"| {r['symbol']} | {trigger} | {confirm} | "
                   f"{m['total_trades']} | {m['win_rate']:.1%} | ${m['total_profit']:.2f} | {m['sharpe_ratio']:.2f} |\n")

        f.write("\n---\n")
        f.write("*Generated by StrategyFactory Portfolio Backtest*\n")

    # Also save JSON results
    json_file = report_dir / f"{portfolio_name}_results_{timestamp}.json"
    with open(json_file, 'w') as f:
        json.dump({
            "portfolio": portfolio_name,
            "timeframe": timeframe,
            "generated": datetime.now().isoformat(),
            "aggregate": {
                "total_profit": total_profit,
                "total_trades": total_trades,
                "avg_win_rate": avg_win_rate,
                "avg_sharpe": avg_sharpe
            },
            "strategies": results
        }, f, indent=2, default=str)

    return report_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Portfolio Backtest")
    parser.add_argument('--portfolio', '-p', required=True, help='Path to portfolio JSON file')
    parser.add_argument('--balance', '-b', type=float, default=10000, help='Initial balance')
    parser.add_argument('--bars', type=int, default=5000, help='Number of historical bars')
    parser.add_argument('--risk', '-r', type=float, default=0.02, help='Risk per trade (default 0.02 = 2%)')

    args = parser.parse_args()

    run_portfolio_backtest(args.portfolio, args.balance, args.bars, args.risk)
