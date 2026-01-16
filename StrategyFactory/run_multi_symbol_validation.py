"""
Multi-Symbol Validation Script
Tests the optimized strategy across multiple symbols to verify robustness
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


def run_validation():
    """Run validation across multiple symbols"""
    logger.info("="*80)
    logger.info("STRATEGY FACTORY - MULTI-SYMBOL VALIDATION")
    logger.info("="*80)
    
    # Configuration - Optimized Parameters
    params = {
        "trix": 14,
        "aroon": 20,
        "ema": 150,
        "atr_mult": 2.0
    }
    
    symbols = ["EURUSD", "GBPUSD", "USDJPY"]
    timeframe = "H1"
    bars = 2000
    initial_balance = 10000
    
    # Initialize strategy
    strategy = TrixAroonEmaStrategy(
        trix_period=params['trix'],
        aroon_period=params['aroon'],
        atr_period=14,
        ema_period=params['ema'],
        atr_multiplier=params['atr_mult'],
        max_hold_candles=20
    )
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5")
        return
    
    results = {}
    
    try:
        total_pips_all = 0
        total_trades_all = 0
        
        for symbol in symbols:
            logger.info(f"\nProcessing {symbol}...")
            
            # Get data
            price_data = client.get_price_data(symbol, timeframe, count=bars)
            
            if price_data is None:
                logger.error(f"Failed to get data for {symbol}")
                continue
            
            # Run backtest
            engine = BacktestEngine(strategy, initial_balance=initial_balance)
            res = engine.run(price_data)
            metrics = res['metrics']
            
            # Log results
            logger.info(f"Results for {symbol}:")
            logger.info(f"  WR: {metrics['win_rate']:.2%} ({metrics['wins']}/{metrics['total_trades']})")
            logger.info(f"  Pips: {metrics['total_pips']:.1f}")
            logger.info(f"  Profit: ${metrics['total_profit']:.2f}")
            logger.info(f"  DD: {metrics['max_drawdown_pct']:.2f}%")
            
            results[symbol] = metrics
            total_pips_all += metrics['total_pips']
            total_trades_all += metrics['total_trades']
            
        logger.info("\n" + "="*80)
        logger.info("CROSS-SYMBOL SUMMARY")
        logger.info("="*80)
        
        logger.info(f"Total Trades: {total_trades_all}")
        logger.info(f"Total Pips: {total_pips_all:.1f}")
        
        passed_symbols = [s for s, m in results.items() if m['total_profit'] > 0]
        logger.info(f"Profitable Symbols: {len(passed_symbols)}/{len(symbols)} ({', '.join(passed_symbols)})")
        
        # Save validation report
        output_dir = Path(__file__).parent / "reports"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        report = {
            "timestamp": timestamp,
            "params": params,
            "results": results,
            "summary": {
                "total_trades": total_trades_all,
                "total_pips": total_pips_all,
                "profitable_symbols": passed_symbols
            }
        }
        
        with open(output_dir / f"validation_multisymbol_{timestamp}.json", 'w') as f:
            json.dump(report, f, indent=2)
            
    finally:
        client.disconnect()


if __name__ == "__main__":
    run_validation()
