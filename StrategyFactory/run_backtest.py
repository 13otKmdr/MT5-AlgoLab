"""
Main Backtest Runner
Executes backtest and validates results against discovery engine findings
"""
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from backtesting.engine import BacktestEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/strategy_config.json") -> dict:
    """Load strategy configuration"""
    config_file = Path(__file__).parent / config_path
    with open(config_file, 'r') as f:
        return json.load(f)


def run_backtest():
    """Run backtest and validate results"""
    logger.info("="*80)
    logger.info("STRATEGY FACTORY - BACKTEST EXECUTION")
    logger.info("="*80)
    
    # Load configuration
    config = load_config()
    logger.info(f"Loaded configuration: {config['strategy']['name']}")
    
    # Initialize strategy
    strategy = TrixAroonEmaStrategy(
        trix_period=config['strategy']['trigger']['period'],
        aroon_period=config['strategy']['confirmation']['period'],
        atr_period=config['strategy']['exit']['period'],
        ema_period=config['strategy']['baseline']['period'],
        atr_multiplier=config['strategy']['exit']['multiplier'],
        max_hold_candles=config['strategy']['max_hold_candles']
    )
    
    # Connect to MT5 and get data
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5")
        return
    
    logger.info("Connected to MT5")
    
    try:
        # Get price data
        symbol = config['backtest']['symbol']
        timeframe = config['backtest']['timeframe']
        bars = config['backtest']['bars']
        
        logger.info(f"Fetching {bars} bars of {symbol} {timeframe} data...")
        price_data = client.get_price_data(symbol, timeframe, count=bars)
        
        if price_data is None:
            logger.error(f"Failed to get price data for {symbol}")
            return
        
        logger.info(f"Retrieved {len(price_data)} bars")
        
        # Initialize backtest engine
        engine = BacktestEngine(
            strategy=strategy,
            initial_balance=config['backtest']['initial_balance'],
            lot_size=config['backtest']['lot_size']
        )
        
        # Run backtest
        logger.info("\nRunning backtest...")
        results = engine.run(price_data)
        
        # Display results
        logger.info("\n" + "="*80)
        logger.info("BACKTEST RESULTS")
        logger.info("="*80)
        
        metrics = results['metrics']
        logger.info(f"\nPerformance Metrics:")
        logger.info(f"  Total Trades: {metrics['total_trades']}")
        logger.info(f"  Wins: {metrics['wins']}")
        logger.info(f"  Losses: {metrics['losses']}")
        logger.info(f"  Win Rate: {metrics['win_rate']:.2%}")
        logger.info(f"  Total Pips: {metrics['total_pips']:+.2f}")
        logger.info(f"  Avg Pips/Trade: {metrics['avg_pips']:+.2f}")
        logger.info(f"  Edge Score: {metrics['edge_score']:+.3f}")
        
        logger.info(f"\nRisk Metrics:")
        logger.info(f"  Max Drawdown: ${metrics['max_drawdown']:.2f} ({metrics['max_drawdown_pct']:.2f}%)")
        logger.info(f"  Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
        logger.info(f"  Profit Factor: {metrics['profit_factor']:.2f}")
        logger.info(f"  Recovery Factor: {metrics['recovery_factor']:.2f}")

        logger.info(f"\nSlippage Metrics:")
        logger.info(f"  Total Slippage: {metrics['total_slippage']:.2f} pips")
        logger.info(f"  Avg Slippage/Trade: {metrics['avg_slippage_per_trade']:.2f} pips")
        logger.info(f"  Slippage Impact: {metrics['slippage_impact_pct']:.2f}% of profit")

        logger.info(f"\nAccount Metrics:")
        logger.info(f"  Initial Balance: ${results['initial_balance']:.2f}")
        logger.info(f"  Final Balance: ${results['final_balance']:.2f}")
        logger.info(f"  Total Profit: ${metrics['total_profit']:.2f}")
        logger.info(f"  Return: {metrics['return_pct']:.2f}%")
        
        # Validate against expected performance
        logger.info("\n" + "="*80)
        logger.info("VALIDATION AGAINST DISCOVERY ENGINE")
        logger.info("="*80)
        
        expected = config['expected_performance']
        
        logger.info(f"\nWin Rate:")
        logger.info(f"  Expected: {expected['win_rate']:.2%}")
        logger.info(f"  Actual: {metrics['win_rate']:.2%}")
        logger.info(f"  Difference: {(metrics['win_rate'] - expected['win_rate']):.2%}")
        
        logger.info(f"\nTotal Pips:")
        logger.info(f"  Expected: {expected['total_pips']:+.2f}")
        logger.info(f"  Actual: {metrics['total_pips']:+.2f}")
        logger.info(f"  Difference: {(metrics['total_pips'] - expected['total_pips']):+.2f}")
        
        logger.info(f"\nEdge Score:")
        logger.info(f"  Expected: {expected['edge_score']:+.3f}")
        logger.info(f"  Actual: {metrics['edge_score']:+.3f}")
        logger.info(f"  Difference: {(metrics['edge_score'] - expected['edge_score']):+.3f}")
        
        # Check if results are within acceptable range
        wr_diff = abs(metrics['win_rate'] - expected['win_rate'])
        pips_diff_pct = abs((metrics['total_pips'] - expected['total_pips']) / expected['total_pips'])
        
        if wr_diff < 0.02 and pips_diff_pct < 0.10:
            logger.info("\n✅ VALIDATION PASSED - Results match discovery engine findings")
        else:
            logger.warning("\n⚠️  VALIDATION WARNING - Results differ from discovery engine")
            logger.warning(f"   Win Rate Diff: {wr_diff:.2%} (threshold: 2%)")
            logger.warning(f"   Pips Diff: {pips_diff_pct:.2%} (threshold: 10%)")
        
        # Save results
        output_dir = Path(__file__).parent / "reports"
        output_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = output_dir / f"backtest_results_{timestamp}.json"
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"\n📁 Results saved to: {results_file}")
        logger.info("="*80)
        
    finally:
        client.disconnect()
        logger.info("Disconnected from MT5")


if __name__ == "__main__":
    run_backtest()
