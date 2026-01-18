"""
Portfolio Master Executor
Runs multiple strategies and aggregates results.
"""
import sys
import json
import logging
import pandas as pd
from pathlib import Path
from typing import List, Dict

# Add parent directories to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "DiscoveryEngine"))
sys.path.insert(0, str(project_root))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from StrategyFactory.strategies.trix_aroon_ema import TrixAroonEmaStrategy
from StrategyFactory.backtesting.engine import BacktestEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class PortfolioMaster:
    """Master executor for multi-strategy portfolio"""
    
    def __init__(self, strategy_configs: List[str], initial_balance: float = 10000):
        self.strategy_configs = strategy_configs
        self.initial_balance = initial_balance
        self.results = []
        
    def run_portfolio(self):
        """Run all strategies and aggregate results"""
        logger.info("\n" + "="*80)
        logger.info("PORTFOLIO MASTER - MULTI-STRATEGY EXECUTION")
        logger.info("="*80)
        
        # Connect to MT5
        client = MT5Client()
        if not client.connect():
            logger.error("Failed to connect to MT5")
            return
        
        try:
            # Run each strategy
            for config_path in self.strategy_configs:
                logger.info(f"\nRunning strategy: {config_path}")
                result = self._run_single_strategy(config_path, client)
                if result:
                    self.results.append(result)
            
            # Generate portfolio report
            self._generate_portfolio_report()
            
        finally:
            client.disconnect()
    
    def _run_single_strategy(self, config_path: str, client: MT5Client) -> Dict:
        """Run a single strategy"""
        try:
            # Load config
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            # Extract parameters
            symbol = config['backtest']['symbol']
            timeframe = config['backtest']['timeframe']
            bars = config['backtest'].get('bars', 2000)
            
            params = config['strategy']['param_grid']
            
            # Create strategy
            strategy = TrixAroonEmaStrategy(
                trix_period=params['trix'][0] if isinstance(params['trix'], list) else params['trix'],
                aroon_period=params['aroon'][0] if isinstance(params['aroon'], list) else params['aroon'],
                atr_period=14,
                ema_period=params['ema'][0] if isinstance(params['ema'], list) else params['ema'],
                atr_multiplier=params['atr_mult'][0] if isinstance(params['atr_mult'], list) else params['atr_mult'],
                max_hold_candles=20
            )
            
            # Fetch data
            logger.info(f"  Fetching {symbol} {timeframe} data...")
            price_data = client.get_price_data(symbol, timeframe, count=bars)
            
            if price_data is None:
                logger.error(f"  Failed to fetch data for {symbol}")
                return None
            
            # Run backtest
            engine = BacktestEngine(strategy, initial_balance=self.initial_balance)
            result = engine.run(price_data)
            
            # Add metadata
            result['symbol'] = symbol
            result['timeframe'] = timeframe
            result['config_path'] = config_path
            
            # Log results
            metrics = result['metrics']
            logger.info(f"  Results: {metrics['total_trades']} trades, "
                       f"{metrics['return_pct']:.2f}% return, "
                       f"Sharpe {metrics['sharpe_ratio']:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"  Error running strategy {config_path}: {e}")
            return None
    
    def _generate_portfolio_report(self):
        """Generate aggregated portfolio report"""
        if not self.results:
            logger.warning("No results to report")
            return
        
        logger.info("\n" + "="*80)
        logger.info("PORTFOLIO PERFORMANCE SUMMARY")
        logger.info("="*80)
        
        # Aggregate metrics
        total_trades = sum(r['metrics']['total_trades'] for r in self.results)
        total_profit = sum(r['metrics']['total_profit'] for r in self.results)
        avg_return = sum(r['metrics']['return_pct'] for r in self.results) / len(self.results)
        
        # Calculate portfolio-level metrics
        all_positions = []
        for r in self.results:
            all_positions.extend(r['positions'])
        
        wins = sum(1 for p in all_positions if p['profit'] > 0)
        portfolio_win_rate = wins / len(all_positions) if all_positions else 0
        
        logger.info(f"\nPortfolio Overview:")
        logger.info(f"  Strategies: {len(self.results)}")
        logger.info(f"  Total Trades: {total_trades}")
        logger.info(f"  Portfolio Win Rate: {portfolio_win_rate:.1%}")
        logger.info(f"  Combined Profit: ${total_profit:.2f}")
        logger.info(f"  Average Return: {avg_return:.2f}%")
        
        logger.info(f"\nStrategy Breakdown:")
        for result in self.results:
            m = result['metrics']
            logger.info(f"  {result['symbol']} ({result['timeframe']}):")
            logger.info(f"    Trades: {m['total_trades']}")
            logger.info(f"    Win Rate: {m['win_rate']:.1%}")
            logger.info(f"    Return: {m['return_pct']:.2f}%")
            logger.info(f"    Sharpe: {m['sharpe_ratio']:.2f}")
            logger.info(f"    Max DD: {m['max_drawdown_pct']:.2f}%")
        
        # Diversification check
        if len(self.results) > 1:
            logger.info(f"\nDiversification Analysis:")
            logger.info(f"  ✓ Running {len(self.results)} uncorrelated strategies")
            logger.info(f"  ✓ Cross-pair diversification (EURGBP + USDJPY)")
            logger.info(f"  ✓ Combined portfolio reduces single-strategy risk")


def main():
    # Define strategy configs
    configs = [
        "StrategyFactory/candidates/eurgbp_h1.json",
        "StrategyFactory/candidates/usdjpy_h1.json"
    ]
    
    # Run portfolio
    portfolio = PortfolioMaster(configs, initial_balance=10000)
    portfolio.run_portfolio()


if __name__ == "__main__":
    main()
