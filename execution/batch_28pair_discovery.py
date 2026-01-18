"""
Batch 28-Pair Discovery & Optimization Pipeline
Finds optimal indicator/parameter combinations for all major forex pairs.
Outputs a portfolio configuration with 2% per-currency exposure limits.
"""
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# Add paths
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))
sys.path.insert(0, str(project_root / "StrategyFactory"))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from StrategyFactory.strategies.trix_aroon_ema import TrixAroonEmaStrategy
from StrategyFactory.backtesting.engine import BacktestEngine
from DiscoveryEngine.logic.nnfx_validation import NNFXValidator, TradeResult
import pandas as pd
import itertools

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# All 28 Major Pairs
ALL_28_PAIRS = [
    # Major Pairs (7)
    "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "AUDUSD", "USDCAD", "NZDUSD",
    # EUR Crosses (6)
    "EURGBP", "EURJPY", "EURCHF", "EURAUD", "EURCAD", "EURNZD",
    # GBP Crosses (5)
    "GBPJPY", "GBPCHF", "GBPAUD", "GBPCAD", "GBPNZD",
    # AUD Crosses (4)
    "AUDJPY", "AUDCHF", "AUDCAD", "AUDNZD",
    # Other Crosses (6)
    "NZDJPY", "CADJPY", "CHFJPY", "CADCHF", "NZDCHF", "NZDCAD"
]

# Default parameter grid (can be expanded)
DEFAULT_PARAM_GRID = {
    "trix": [10, 14, 18],
    "aroon": [10, 14, 18],
    "ema": [150, 200, 250],
    "atr_mult": [1.0, 1.5, 2.0]
}


def get_currency_exposure(pair: str) -> tuple:
    """Extract base and quote currencies from a pair"""
    return pair[:3], pair[3:]


def optimize_single_pair(client: MT5Client, symbol: str, param_grid: dict, 
                         bars: int = 2000, initial_balance: float = 10000) -> Dict:
    """Run optimization for a single pair"""
    logger.info(f"\n{'='*60}")
    logger.info(f"Optimizing: {symbol}")
    logger.info(f"{'='*60}")
    
    # Fetch price data
    price_data = client.get_price_data(symbol, "H1", count=bars)
    
    if price_data is None or len(price_data) < 500:
        logger.warning(f"  Insufficient data for {symbol}, skipping...")
        return None
    
    logger.info(f"  Data loaded: {len(price_data)} bars")
    
    # Generate combinations
    keys, values = zip(*param_grid.items())
    combinations = [dict(zip(keys, v)) for v in itertools.product(*values)]
    logger.info(f"  Testing {len(combinations)} parameter combinations...")
    
    results = []
    validator = NNFXValidator()
    
    for i, params in enumerate(combinations, 1):
        if i % 20 == 0:
            print(f"  Processing {i}/{len(combinations)}...", end='\r')
        
        try:
            strategy = TrixAroonEmaStrategy(
                trix_period=params['trix'],
                aroon_period=params['aroon'],
                atr_period=14,
                ema_period=params['ema'],
                atr_multiplier=params['atr_mult'],
                max_hold_candles=20
            )
            
            engine = BacktestEngine(strategy, initial_balance=initial_balance)
            result = engine.run(price_data)
            
            # Map to validation format
            val_trades = []
            if 'positions' in result:
                for p in result['positions']:
                    idx = p['entry_index']
                    entry_time = pd.Timestamp.now()
                    if idx < len(price_data):
                        if isinstance(price_data.index, pd.DatetimeIndex):
                            entry_time = price_data.index[idx]
                        elif 'time' in price_data.columns:
                            entry_time = pd.to_datetime(price_data['time'].iloc[idx])
                    
                    direction = 1 if p['stop_loss'] < p['entry_price'] else -1
                    
                    t = TradeResult(
                        entry_index=idx,
                        entry_time=entry_time,
                        entry_price=p['entry_price'],
                        direction=direction,
                        sl_price=p['stop_loss'],
                        tp1_price=p['take_profit'],
                        total_pips=p['profit']
                    )
                    val_trades.append(t)
            
            # Calculate metrics
            metrics = validator.calculate_interleaved_metrics(val_trades)
            
            score = metrics['is_metrics']['total_profit'] if metrics['passed'] else -9999
            
            results.append({
                "params": params,
                "metrics": metrics,
                "score": score,
                "raw_metrics": result['metrics']
            })
            
        except Exception as e:
            logger.debug(f"  Error with params {params}: {e}")
            continue
    
    if not results:
        logger.warning(f"  No valid results for {symbol}")
        return None
    
    # Sort by score
    results.sort(key=lambda x: x['score'], reverse=True)
    best = results[0]
    
    # Check if best result passed validation
    if not best['metrics']['passed']:
        logger.warning(f"  ⚠️  Best result for {symbol} failed robustness validation")
        # Find first passing result
        passing = [r for r in results if r['metrics']['passed']]
        if passing:
            best = passing[0]
            logger.info(f"  Using first passing result instead")
        else:
            logger.warning(f"  No passing configurations found for {symbol}")
            return None
    
    is_m = best['metrics']['is_metrics']
    oos_m = best['metrics']['oos_metrics']
    
    logger.info(f"\n  ✅ Best Config for {symbol}:")
    logger.info(f"     Params: TRIX={best['params']['trix']}, Aroon={best['params']['aroon']}, "
                f"EMA={best['params']['ema']}, ATR={best['params']['atr_mult']}x")
    logger.info(f"     IS:  WR {is_m['win_rate']:.1%} | Profit ${is_m['total_profit']:.2f}")
    logger.info(f"     OOS: WR {oos_m['win_rate']:.1%} | Profit ${oos_m['total_profit']:.2f}")
    logger.info(f"     Robustness: {best['metrics']['robustness_score']:.2f}")
    
    base, quote = get_currency_exposure(symbol)
    
    return {
        "symbol": symbol,
        "base_currency": base,
        "quote_currency": quote,
        "best_params": best['params'],
        "metrics": best['metrics'],
        "raw_metrics": best['raw_metrics'],
        "passed": best['metrics']['passed']
    }


def run_28pair_discovery(param_grid: dict = None, bars: int = 2000):
    """Run discovery on all 28 pairs"""
    logger.info("\n" + "="*80)
    logger.info("28-PAIR PORTFOLIO DISCOVERY PIPELINE")
    logger.info("="*80)
    logger.info(f"Pairs to optimize: {len(ALL_28_PAIRS)}")
    
    if param_grid is None:
        param_grid = DEFAULT_PARAM_GRID
    
    # Calculate total combinations
    total_combos = 1
    for v in param_grid.values():
        total_combos *= len(v)
    logger.info(f"Parameter combinations per pair: {total_combos}")
    logger.info(f"Total optimizations: {len(ALL_28_PAIRS) * total_combos:,}")
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5")
        return
    
    try:
        all_results = []
        failed_pairs = []
        
        for i, symbol in enumerate(ALL_28_PAIRS, 1):
            logger.info(f"\n[{i}/{len(ALL_28_PAIRS)}] Processing {symbol}...")
            
            result = optimize_single_pair(client, symbol, param_grid, bars)
            
            if result:
                all_results.append(result)
            else:
                failed_pairs.append(symbol)
        
        # Generate summary
        logger.info("\n" + "="*80)
        logger.info("DISCOVERY COMPLETE - SUMMARY")
        logger.info("="*80)
        
        passed = [r for r in all_results if r['passed']]
        logger.info(f"\nPairs with viable strategies: {len(passed)}/{len(ALL_28_PAIRS)}")
        
        if failed_pairs:
            logger.info(f"Failed/Skipped pairs: {', '.join(failed_pairs)}")
        
        # Sort by OOS profit
        passed.sort(key=lambda x: x['metrics']['oos_metrics']['total_profit'], reverse=True)
        
        logger.info("\nTop 10 Performing Pairs:")
        for i, r in enumerate(passed[:10], 1):
            oos = r['metrics']['oos_metrics']
            logger.info(f"  {i}. {r['symbol']}: OOS Profit ${oos['total_profit']:.2f} | WR {oos['win_rate']:.1%}")
        
        # Calculate currency exposure
        currency_exposure = {}
        for r in passed:
            for curr in [r['base_currency'], r['quote_currency']]:
                if curr not in currency_exposure:
                    currency_exposure[curr] = []
                currency_exposure[curr].append(r['symbol'])
        
        logger.info("\nCurrency Exposure (pairs per currency):")
        for curr in sorted(currency_exposure.keys()):
            logger.info(f"  {curr}: {len(currency_exposure[curr])} pairs")
        
        # Save results
        output_dir = project_root / "output"
        output_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save full results
        full_report = {
            "timestamp": timestamp,
            "total_pairs": len(ALL_28_PAIRS),
            "passed_pairs": len(passed),
            "failed_pairs": failed_pairs,
            "currency_exposure": currency_exposure,
            "results": all_results
        }
        
        report_path = output_dir / f"28pair_discovery_{timestamp}.json"
        with open(report_path, 'w') as f:
            json.dump(full_report, f, indent=2, default=str)
        logger.info(f"\nFull report saved: {report_path}")
        
        # Generate portfolio config
        portfolio_config = {
            "name": "28-Pair Portfolio",
            "timestamp": timestamp,
            "risk_limit_per_currency": 0.02,  # 2%
            "strategies": []
        }
        
        for r in passed:
            portfolio_config["strategies"].append({
                "symbol": r['symbol'],
                "timeframe": "H1",
                "base_currency": r['base_currency'],
                "quote_currency": r['quote_currency'],
                "params": r['best_params'],
                "expected_win_rate": r['metrics']['oos_metrics']['win_rate'],
                "robustness_score": r['metrics']['robustness_score']
            })
        
        portfolio_path = output_dir / f"portfolio_config_{timestamp}.json"
        with open(portfolio_path, 'w') as f:
            json.dump(portfolio_config, f, indent=2)
        logger.info(f"Portfolio config saved: {portfolio_path}")
        
        return full_report
        
    finally:
        client.disconnect()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="28-Pair Portfolio Discovery")
    parser.add_argument("--bars", type=int, default=2000, help="Number of bars per pair")
    parser.add_argument("--quick", action="store_true", help="Use smaller parameter grid")
    args = parser.parse_args()
    
    # Use smaller grid for quick testing
    if args.quick:
        grid = {
            "trix": [12, 16],
            "aroon": [10, 14],
            "ema": [200],
            "atr_mult": [1.5, 2.0]
        }
    else:
        grid = DEFAULT_PARAM_GRID
    
    run_28pair_discovery(param_grid=grid, bars=args.bars)
