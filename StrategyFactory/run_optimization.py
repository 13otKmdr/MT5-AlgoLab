"""
Parameter Optimization Script
Runs grid search optimization on TRIX strategy parameters with OOS validation
"""
import sys
import json
import logging
import itertools
import pandas as pd
from pathlib import Path
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from backtesting.engine import BacktestEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def run_single_optimization(args):
    """Run a single backtest for optimization"""
    params, price_data, initial_balance = args
    
    strategy = TrixAroonEmaStrategy(
        trix_period=params['trix'],
        aroon_period=params['aroon'],
        atr_period=14,
        ema_period=params['ema'],
        atr_multiplier=params['atr_mult'],
        max_hold_candles=20
    )
    
    engine = BacktestEngine(strategy, initial_balance=initial_balance)
    results = engine.run(price_data)
    
    return {
        "params": params,
        "metrics": results['metrics']
    }


def run_optimization():
    """Execute grid search optimization"""
    logger.info("="*80)
    logger.info("STRATEGY FACTORY - PARAMETER OPTIMIZATION")
    logger.info("="*80)
    
    # Configuration
    symbol = "EURUSD"
    timeframe = "H1"
    bars = 2000  # More data for optimization
    split_ratio = 0.7  # 70% training, 30% testing
    initial_balance = 10000
    
    # Parameter Grid
    param_grid = {
        "trix": [10, 12, 14, 16],
        "aroon": [10, 14, 20],
        "ema": [150, 200, 250],
        "atr_mult": [1.5, 2.0, 2.5]
    }
    
    # Generate combinations
    keys, values = zip(*param_grid.items())
    combinations = [dict(zip(keys, v)) for v in itertools.product(*values)]
    logger.info(f"Total Combinations: {len(combinations)}")
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5")
        return
    
    try:
        # Get data
        logger.info(f"Fetching {bars} bars of {symbol} {timeframe}...")
        all_data = client.get_price_data(symbol, timeframe, count=bars)
        
        if all_data is None:
            logger.error("Failed to fetch data")
            return
            
        # Split data
        split_idx = int(len(all_data) * split_ratio)
        train_data = all_data.iloc[:split_idx].copy()
        test_data = all_data.iloc[split_idx:].copy()
        test_data.reset_index(drop=True, inplace=True)
        
        logger.info(f"In-Sample (Train): {len(train_data)} bars")
        logger.info(f"Out-of-Sample (Test): {len(test_data)} bars")
        
        # Run In-Sample Optimization
        logger.info("\nRunning In-Sample Optimization...")
        
        results = []
        # Run sequentially for simplicity and stability (MT5 client isn't thread-safe for data, but here we passed data)
        # We can use parallelism if we handle data passing correctly
        
        for i, params in enumerate(combinations, 1):
            if i % 10 == 0:
                print(f"Processing {i}/{len(combinations)}...", end='\r')
                
            res = run_single_optimization((params, train_data, initial_balance))
            
            # Simple filter: Win Rate > 50% and Positive Profit
            metrics = res['metrics']
            if metrics['win_rate'] > 0.50 and metrics['total_profit'] > 0:
                res['score'] = metrics['total_pips'] * metrics['win_rate']  # Custom score
                results.append(res)
        
        logger.info(f"\nOptimization complete. Found {len(results)} profitable combinations.")
        
        # Sort by Score
        results.sort(key=lambda x: x['score'], reverse=True)
        top_results = results[:5]
        
        logger.info("\n" + "="*80)
        logger.info("TOP 5 IN-SAMPLE CONFIGURATIONS")
        logger.info("="*80)
        
        for i, res in enumerate(top_results, 1):
            p = res['params']
            m = res['metrics']
            logger.info(f"{i}. TRIX={p['trix']}, Aroon={p['aroon']}, EMA={p['ema']}, ATR={p['atr_mult']}x")
            logger.info(f"   WR: {m['win_rate']:.2%}, Pips: {m['total_pips']:.1f}, Profit: ${m['total_profit']:.2f}")
            
        # Validate Top Result on Out-of-Sample Data
        best_params = top_results[0]['params']
        logger.info("\n" + "="*80)
        logger.info("OUT-OF-SAMPLE VALIDATION (Best Config)")
        logger.info("="*80)
        logger.info(f"Testing: {best_params}")
        
        oos_results = run_single_optimization((best_params, test_data, initial_balance))
        oos_m = oos_results['metrics']
        
        logger.info(f"WR: {oos_m['win_rate']:.2%}")
        logger.info(f"Pips: {oos_m['total_pips']:.1f}")
        logger.info(f"Profit: ${oos_m['total_profit']:.2f}")
        logger.info(f"Trades: {oos_m['total_trades']}")
        logger.info(f"Drawdown: {oos_m['max_drawdown_pct']:.2f}%")
        
        insample_m = top_results[0]['metrics']
        
        # Robustness Check
        wr_drop = insample_m['win_rate'] - oos_m['win_rate']
        logger.info(f"\nRobustness Check:")
        logger.info(f"Win Rate Drop: {wr_drop:.2%}")
        
        if wr_drop < 0.10 and oos_m['total_profit'] > 0:
            logger.info("✅ STRATEGY ROBUST (Passed OOS Validation)")
        else:
            logger.warning("⚠️ STRATEGY FRAGILE (Failed OOS Validation)")
            
        # Save Results
        output_dir = Path(__file__).parent / "reports"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        final_report = {
            "best_params": best_params,
            "in_sample": insample_m,
            "out_of_sample": oos_m,
            "all_top_configs": top_results
        }
        
        with open(output_dir / f"optimization_{timestamp}.json", 'w') as f:
            json.dump(final_report, f, indent=2)
            
    finally:
        client.disconnect()

if __name__ == "__main__":
    run_optimization()
