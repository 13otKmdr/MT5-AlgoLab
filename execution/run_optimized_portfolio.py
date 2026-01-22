"""
Optimized Portfolio Runner
Executes the generated portfolio configurations using the Strategy Factory.
"""
import sys
import json
import logging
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

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PortfolioRunner")

class OptimizedPortfolioRunner:
    def __init__(self, portfolio_files: List[Path], initial_balance: float = 10000):
        self.portfolio_files = portfolio_files
        self.initial_balance = initial_balance
        self.results = {}  # timeframe -> list of strategy results
        
    def run(self):
        logger.info("="*80)
        logger.info("OPTIMIZED PORTFOLIO EXECUTION")
        logger.info("="*80)
        
        client = MT5Client()
        if not client.connect():
            logger.error("Failed to connect to MT5")
            return
            
        try:
            for p_file in self.portfolio_files:
                self._run_portfolio(p_file, client)
                
            self._generate_final_report()
            
        finally:
            client.disconnect()
            
    def _run_portfolio(self, p_file: Path, client: MT5Client):
        with open(p_file, 'r') as f:
            config = json.load(f)
            
        desc = config.get('description', p_file.stem)
        timeframe = config.get('timeframe', 'Unknown')
        strategies = config.get('strategies', [])
        
        logger.info(f"\nRunning Portfolio: {desc} ({len(strategies)} strategies)")
        
        portfolio_results = []
        
        for strat_cfg in strategies:
            symbol = strat_cfg['symbol']
            logger.info(f"  Executing {symbol}...")
            
            # Fetch Data
            # Note: We need enough data for the strategy. 
            # 5000 bars standard for verification, can be adjusted.
            count = 5000 
            price_data = client.get_price_data(symbol, timeframe, count=count)
            
            if price_data is None:
                logger.warning(f"    No data for {symbol}")
                continue
                
            # Create Strategy
            strategy = DynamicNNFXStrategy(strat_cfg['strategy'])
            
            # Run Backtest
            engine = BacktestEngine(strategy, initial_balance=self.initial_balance)
            result = engine.run(price_data)
            
            # Add context
            result['symbol'] = symbol
            result['timeframe'] = timeframe
            result['strategy_name'] = strategy.get_strategy_info()['name']
            
            portfolio_results.append(result)
            
            metrics = result['metrics']
            logger.info(f"    -> Profit: ${metrics['total_profit']:.2f}, WR: {metrics['win_rate']:.1%}, Sharpe: {metrics['sharpe_ratio']:.2f}")
            
        self.results[timeframe] = portfolio_results
        
    def _generate_final_report(self):
        report_path = project_root / "StrategyFactory" / "reports"
        report_path.mkdir(parents=True, exist_ok=True)
        report_file = report_path / "optimized_portfolios_report.md"
        
        with open(report_file, 'w') as f:
            f.write("# Optimized Portfolio Performance Report\n\n")
            
            for tf, results in self.results.items():
                if not results: continue
                
                total_profit = sum(r['metrics']['total_profit'] for r in results)
                total_trades = sum(r['metrics']['total_trades'] for r in results)
                avg_wr = sum(r['metrics']['win_rate'] for r in results) / len(results)
                
                f.write(f"## {tf} Portfolio\n")
                f.write(f"**Total Strategies:** {len(results)}\n\n")
                f.write(f"**Aggregate Performance:**\n")
                f.write(f"- Total Profit: ${total_profit:.2f}\n")
                f.write(f"- Total Trades: {total_trades}\n")
                f.write(f"- Avg Win Rate: {avg_wr:.1%}\n\n")
                
                f.write("| Symbol | Strategy | Profit | Win Rate | Sharpe |\n")
                f.write("|--------|----------|--------|----------|--------|\n")
                
                for r in results:
                    m = r['metrics']
                    s_name = r['strategy_name'].replace("DynamicNNFX_", "")
                    f.write(f"| {r['symbol']} | {s_name} | ${m['total_profit']:.2f} | {m['win_rate']:.1%} | {m['sharpe_ratio']:.2f} |\n")
                
                f.write("\n---\n\n")
                
        logger.info(f"\nReport generated at {report_file}")

def main():
    base_dir = Path(__file__).parent.parent / "StrategyFactory" / "portfolios"
    
    # Run all portfolio files found
    portfolio_files = list(base_dir.glob("Forex_Majors_*.json"))
    
    if not portfolio_files:
        logger.error("No portfolio files found. Run generate_portfolios.py first.")
        return
        
    runner = OptimizedPortfolioRunner(portfolio_files)
    runner.run()

if __name__ == "__main__":
    main()
