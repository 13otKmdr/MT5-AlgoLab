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
sys.path.insert(0, str(Path(__file__).parent.parent)) # Project Root (for execution module)
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from backtesting.engine import BacktestEngine
from logic.nnfx_validation import NNFXValidator, TradeResult 
from DiscoveryEngine.utils.atomic_file import atomic_write_json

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
        "metrics": results['metrics'],
        "positions": results['positions'] # Added
    }


import argparse

def run_optimization(config_path: str = None):
    """Execute grid search optimization"""
    logger.info("="*80)
    logger.info("STRATEGY FACTORY - PARAMETER OPTIMIZATION")
    logger.info("="*80)
    
    # Defaults
    config = {
        "backtest": {
            "symbol": "EURUSD",
            "timeframe": "H1",
            "bars": 2000,
            "split_ratio": 0.7,
            "initial_balance": 10000
        },
        "strategy": {
            "param_grid": {
                "trix": [10, 12, 14, 16],
                "aroon": [10, 14, 20],
                "ema": [150, 200, 250],
                "atr_mult": [1.5, 2.0, 2.5]
            }
        }
    }

    # Load from file if provided
    if config_path:
        try:
            with open(config_path, 'r') as f:
                loaded_conf = json.load(f)
                if 'backtest' in loaded_conf: config['backtest'].update(loaded_conf['backtest'])
                if 'strategy' in loaded_conf: config['strategy'].update(loaded_conf['strategy'])
                logger.info(f"Loaded configuration from {config_path}")
        except Exception as e:
            logger.error(f"Failed to load config file: {e}")
            return

    # Extract Backtest Config
    b_conf = config['backtest']
    symbol = b_conf['symbol']
    timeframe = b_conf['timeframe']
    bars = b_conf['bars']
    initial_balance = b_conf['initial_balance']
    
    # Extract Parameter Grid
    param_grid = config['strategy']['param_grid']
    
    # Generate combinations
    keys, values = zip(*param_grid.items())
    combinations = [dict(zip(keys, v)) for v in itertools.product(*values)]
    logger.info(f"Target: {symbol} ({timeframe}) | Total Combinations: {len(combinations)}")
    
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
            
        logger.info(f"Data Loaded: {len(all_data)} bars")
        
        # Pre-calculate timestamps for fast access
        timestamps = []
        if isinstance(all_data.index, pd.DatetimeIndex):
            timestamps = all_data.index.tolist()
        elif 'time' in all_data.columns:
            timestamps = pd.to_datetime(all_data['time']).tolist()

        # Run Optimization
        logger.info("\nRunning Optimization (Interleaved Validation)...")
        
        results = []
        validator = NNFXValidator()
        
        for i, params in enumerate(combinations, 1):
            if i % 10 == 0:
                print(f"Processing {i}/{len(combinations)}...", end='\r')
                
            # Run on FULL Data
            res = run_single_optimization((params, all_data, initial_balance))
            
            # Map Positions to TradeResult for Validator
            val_trades = []
            if 'positions' in res:
                for p in res['positions']:
                    idx = p['entry_index']
                    
                    # Safe timestamp lookup
                    entry_time = pd.Timestamp.now() # Fallback
                    if idx < len(timestamps):
                        entry_time = timestamps[idx]
                    
                    # Infer Direction if missing
                    # If SL < Entry -> Long (1). If SL > Entry -> Short (-1).
                    direction = 1
                    ep = p['entry_price']
                    sl = p['stop_loss']
                    if sl > 0:
                        direction = 1 if sl < ep else -1
                    
                    t = TradeResult(
                        entry_index=idx,
                        entry_time=entry_time,
                        entry_price=ep,
                        direction=direction,
                        sl_price=sl,
                        tp1_price=p['take_profit'],
                        total_pips=p['profit'] # Using profit as proxy
                    )
                    val_trades.append(t)
            
            # Calculate Interleaved Metrics
            metrics = validator.calculate_interleaved_metrics(val_trades)
            
            res['metrics'] = metrics 
            # Score: In-Sample Profit, filtered by Pass status
            res['score'] = metrics['is_metrics']['total_profit'] if metrics['passed'] else -9999
            
            results.append(res)
        
        logger.info(f"\nOptimization complete. Processed {len(results)} combinations.")
        
        # Sort by Score
        results.sort(key=lambda x: x['score'], reverse=True)
        top_results = results[:5]
        
        if not top_results:
             logger.warning("No results to report.")
             return

        logger.info("\n" + "="*80)
        logger.info("TOP 5 CONFIGURATIONS (Sorted by Robust Profit)")
        logger.info("="*80)
        
        for i, res in enumerate(top_results, 1):
            p = res['params']
            m = res['metrics']
            is_m = m['is_metrics']
            oos_m = m['oos_metrics']
            
            logger.info(f"{i}. TRIX={p['trix']}, Aroon={p['aroon']}, EMA={p['ema']}, ATR={p['atr_mult']}x")
            logger.info(f"   Shape: IS_WR {is_m['win_rate']:.1%} | OOS_WR {oos_m['win_rate']:.1%} | Robustness: {m['robustness_score']:.2f}")
            logger.info(f"   Profit: IS ${is_m['total_profit']:.1f} | OOS ${oos_m['total_profit']:.1f}")

        # Check Best Result
        best_result = top_results[0]
        if not best_result['metrics']['passed']:
            logger.warning("\n⚠️  WARNING: Best result failed Robustness Validation.")
            
        # Save Results
        output_dir = Path(__file__).parent / "reports"
        output_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        final_report = {
            "best_params": best_result['params'],
            "metrics": best_result['metrics'],
            "all_top_configs": top_results
        }
        
        out_path = output_dir / f"optimization_{timestamp}.json"
        atomic_write_json(out_path, final_report, indent=2, default=str)
            
        logger.info(f"\nSaved detailed report to: {out_path}")
            
    finally:
        client.disconnect()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", help="Path to optimization config JSON")
    args = parser.parse_args()
    
    run_optimization(args.config)
