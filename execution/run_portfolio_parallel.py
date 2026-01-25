"""
Parallel Optimized Portfolio Runner
Executes a single timeframe portfolio for parallel execution.
Usage: python run_portfolio_parallel.py --timeframe H1
"""
import sys
import json
import logging
import argparse
from pathlib import Path
from typing import Dict, List
import pandas as pd

# Add parent directories to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
from StrategyFactory.backtesting.engine import BacktestEngine


def setup_logging(timeframe: str):
    """Setup logging with timeframe-specific log file"""
    # Log files go in StrategyFactory/logs/
    logs_dir = project_root / "StrategyFactory" / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / f"strategy_factory_{timeframe}.log"
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(f"StrategyFactory_{timeframe}")


class ParallelPortfolioRunner:
    def __init__(self, timeframe: str, initial_balance: float = 10000, portfolio_path=None):
        self.timeframe = timeframe
        self.initial_balance = initial_balance
        self.results = []
        self.logger = setup_logging(timeframe)
        self.portfolio_path = portfolio_path
        
    def run(self):
        self.logger.info("="*80)
        self.logger.info(f"STRATEGY FACTORY - {self.timeframe} PORTFOLIO")
        self.logger.info("="*80)
        
        # Determine portfolio file
        if self.portfolio_path:
            portfolio_path = Path(self.portfolio_path)
        else:
            portfolio_path = project_root / "StrategyFactory" / "portfolios" / f"Forex_Majors_{self.timeframe}.json"
        
        if not portfolio_path.exists():
            self.logger.error(f"Portfolio file not found: {portfolio_path}")
            return
        
        client = MT5Client()
        if not client.connect():
            self.logger.error("Failed to connect to MT5")
            return
            
        try:
            self._run_portfolio(portfolio_path, client)
            self._generate_report()
        finally:
            client.disconnect()
            
    def _run_portfolio(self, p_file: Path, client: MT5Client):
        with open(p_file, 'r') as f:
            config = json.load(f)
            
        desc = config.get('description', p_file.stem)
        strategies = config.get('strategies', [])
        
        self.logger.info(f"\nRunning: {desc} ({len(strategies)} strategies)")
        
        for strat_cfg in strategies:
            symbol = strat_cfg['symbol']
            self.logger.info(f"  Executing {symbol}...")
            
            count = 5000 
            price_data = client.get_price_data(symbol, self.timeframe, count=count)
            
            if price_data is None:
                self.logger.warning(f"    No data for {symbol}")
                continue
                
            # Create Strategy
            strategy = DynamicNNFXStrategy(strat_cfg['strategy'])
            
            # Run Backtest
            engine = BacktestEngine(strategy, initial_balance=self.initial_balance)
            result = engine.run(price_data)
            
            # Add context
            result['symbol'] = symbol
            result['timeframe'] = self.timeframe
            result['strategy_name'] = strategy.get_strategy_info()['name']
            
            self.results.append(result)
            
            metrics = result['metrics']
            self.logger.info(f"    -> Profit: ${metrics['total_profit']:.2f}, WR: {metrics['win_rate']:.1%}, Sharpe: {metrics['sharpe_ratio']:.2f}")
        
    def _generate_report(self):
        if not self.results:
            self.logger.warning("No results to report.")
            return
            
        report_path = project_root / "StrategyFactory" / "reports"
        report_path.mkdir(parents=True, exist_ok=True)
        
        # Use portfolio filename for report
        p_stem = Path(self.portfolio_path).stem if self.portfolio_path else f"portfolio_report_{self.timeframe}"
        report_file = report_path / f"report_{p_stem}.md"
        
        total_profit = sum(r['metrics']['total_profit'] for r in self.results)
        total_trades = sum(r['metrics']['total_trades'] for r in self.results)
        avg_wr = sum(r['metrics']['win_rate'] for r in self.results) / len(self.results)
        
        with open(report_file, 'w') as f:
            f.write(f"# {self.timeframe} Portfolio Performance Report - {p_stem}\n\n")
            f.write(f"**Total Strategies:** {len(self.results)}\n\n")
            f.write(f"**Aggregate Performance:**\n")
            f.write(f"- Total Profit: ${total_profit:.2f}\n")
            f.write(f"- Total Trades: {total_trades}\n")
            f.write(f"- Avg Win Rate: {avg_wr:.1%}\n\n")
            
            f.write("| Symbol | Strategy | Profit | Win Rate | Sharpe |\n")
            f.write("|--------|----------|--------|----------|--------|\n")
            
            for r in self.results:
                m = r['metrics']
                s_name = r['strategy_name'].replace("DynamicNNFX_", "")
                f.write(f"| {r['symbol']} | {s_name} | ${m['total_profit']:.2f} | {m['win_rate']:.1%} | {m['sharpe_ratio']:.2f} |\n")
                
        self.logger.info(f"\nReport generated: {report_file}")
        
        # Also save results JSON for merge
        results_file = report_path / f"results_{p_stem}.json"
        with open(results_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        self.logger.info(f"Results JSON: {results_file}")


def main():
    parser = argparse.ArgumentParser(description='Run Strategy Factory for single timeframe')
    parser.add_argument('--timeframe', type=str, required=True,
                        help='Timeframe to process (H1, H4, D1)')
    parser.add_argument('--portfolio', type=str, default=None,
                        help='Path to specific portfolio JSON')
    args = parser.parse_args()
    
    runner = ParallelPortfolioRunner(args.timeframe, portfolio_path=args.portfolio)
    runner.run()


if __name__ == "__main__":
    main()
