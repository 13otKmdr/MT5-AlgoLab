"""
Batch Backtest Runner for Discovery Candidates
Runs all discovery candidates through Strategy Factory backtest engine
"""
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))  # Project root
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from strategies.dynamic_strategy import DynamicNNFXStrategy
from backtesting.engine import BacktestEngine
from backtesting.robustness import MonteCarloSimulator
from StrategyFactory.utils.param_generator import generate_param_combinations



logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def run_batch_backtest(candidates_file: str, output_file: str, bars: int = 5000,
                       trail_mult: float = 1.0, use_trailing: bool = True):
    """Run backtests on all candidates in file"""
    
    # Load candidates
    with open(candidates_file, 'r') as f:
        data = json.load(f)
    
    strategies = data['strategies']
    timeframe = data['timeframe']
    
    logger.info("=" * 80)
    logger.info(f"BATCH BACKTEST - {len(strategies)} Strategies - {timeframe}")
    logger.info("=" * 80)
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5")
        return
    
    # Load exit options
    exit_options_path = Path(__file__).parent / "config" / "exit_options.json"
    if exit_options_path.exists():
        with open(exit_options_path, 'r') as f:
            exit_options = json.load(f)['exits']
    else:
        logger.warning(f"Exit options not found at {exit_options_path}, using default TRIX")
        exit_options = [{"name": "TRIX", "params": {"period": 7}, "signal_type": "cross_zero"}]
        
    # Count total exit parameter combinations
    total_exit_combos = sum(len(generate_param_combinations(e)) for e in exit_options)
    logger.info(f"Loaded {len(exit_options)} exit indicators with {total_exit_combos} total parameter combinations")

    # Results storage
    results = []
    
    # IS/OS Split Ratio
    IS_RATIO = 0.7
    
    try:
        for i, strat_config in enumerate(strategies):
            symbol = strat_config['symbol']
            logger.info(f"\n[{i+1}/{len(strategies)}] {symbol} - {strat_config['trigger']['name']}")
            
            # Get price data once per symbol
            full_data = client.get_price_data(symbol, timeframe, bars)
            if full_data is None:
                logger.warning(f"  Failed to get data for {symbol}")
                continue
            
            # Split data
            # Split data index
            split_idx = int(len(full_data) * IS_RATIO)
            
            logger.info(f"  Split Index: {split_idx} (IS={split_idx}, OS={len(full_data)-split_idx} bars)")
            
            best_is_result = None
            best_is_pips = float('-inf')
            tested_count = 0

            # 1. Optimize Exit on IN-SAMPLE data (with parameter ranges)
            for exit_opt in exit_options:
                param_sets = generate_param_combinations(exit_opt)

                for params in param_sets:
                    tested_count += 1
                    # Build test exit config with specific params
                    test_exit = {
                        'name': exit_opt['name'],
                        'params': params,
                        'signal_type': exit_opt.get('signal_type', 'cross_zero'),
                        'threshold': exit_opt.get('threshold', 0)
                    }

                    current_strat = strat_config.copy()
                    current_strat['exit'] = test_exit

                    try:
                        strategy = DynamicNNFXStrategy(current_strat)
                        engine = BacktestEngine(strategy=strategy, initial_balance=10000, lot_size=0.01,
                                                trail_mult=trail_mult, use_trailing=use_trailing)
                        # Run IS window: 0 to split_idx
                        bt_result = engine.run(full_data, start_index=0, end_index=split_idx)
                        metrics = bt_result['metrics']

                        if metrics['total_pips'] > best_is_pips:
                            best_is_pips = metrics['total_pips']
                            best_is_result = {
                                'config': current_strat,
                                'metrics': metrics,
                                'exit_opt': test_exit
                            }
                    except Exception as e:
                        logger.debug(f"  Error with exit {exit_opt['name']}({params}) on IS: {e}")

            logger.info(f"  Tested {tested_count} exit parameter combinations")
            
            if not best_is_result or best_is_result['metrics']['total_pips'] <= 0:
                logger.warning(f"  No profitable exit found on In-Sample data for {symbol}")
                continue

            # 2. Validate on OUT-OF-SAMPLE data
            best_exit = best_is_result['exit_opt']
            logger.info(f"  Best IS exit: {best_exit['name']}({best_exit['params']}) = {best_is_pips:.1f} pips")
            logger.info(f"  Validating on OS data...")
            try:
                os_strategy = DynamicNNFXStrategy(best_is_result['config'])
                os_engine = BacktestEngine(strategy=os_strategy, initial_balance=10000, lot_size=0.01,
                                           trail_mult=trail_mult, use_trailing=use_trailing)
                # Run OS window: split_idx to End
                os_result = os_engine.run(full_data, start_index=split_idx)
                os_metrics = os_result['metrics']
                
                # Enhanced OS Validation
                if os_metrics['total_pips'] <= 0 or os_metrics['profit_factor'] <= 1.0:
                    logger.warning(f"  FAILED OS Validation: {os_metrics['total_pips']:.1f} pips, PF: {os_metrics['profit_factor']:.2f}")
                    continue
                
                logger.info(f"  PASSED OS Validation: {os_metrics['total_pips']:.1f} pips, WR: {os_metrics['win_rate']:.1%}")
                
                # 3. Monte Carlo Stress Test on COMBINED results
                full_strategy = DynamicNNFXStrategy(best_is_result['config'])
                full_engine = BacktestEngine(strategy=full_strategy, initial_balance=10000, lot_size=0.01,
                                             trail_mult=trail_mult, use_trailing=use_trailing)
                full_bt = full_engine.run(full_data) # Full run default
                full_metrics = full_bt['metrics']
                
                # Global Robustness Check
                if full_metrics['profit_factor'] < 1.1:
                    logger.warning(f"  FAILED Robustness: Low Profit Factor {full_metrics['profit_factor']:.2f}")
                    continue
                    
                if full_metrics['sharpe_ratio'] < 0.05 and full_metrics['total_pips'] < 500:
                   logger.warning(f"  FAILED Robustness: Low Sharpe {full_metrics['sharpe_ratio']:.2f}")
                   continue
                
                # Get trade profits for MC
                trade_profits = [p['profit'] for p in full_bt['positions']]
                mc_results = MonteCarloSimulator.run(trade_profits)
                
                if mc_results['risk_of_ruin'] > 0.01:
                    logger.warning(f"  FAILED Monte Carlo: Risk of Ruin {mc_results['risk_of_ruin']:.1%}")
                    continue
                
                logger.info(f"  PASSED Monte Carlo: MaxDD 95%={mc_results['max_drawdown_95pct']:.1%}")
                
                # 4. Final: Add News Filter for <= H4
                final_config = best_is_result['config'].copy()
                if timeframe in ["M1", "M5", "M15", "M30", "H1", "H4"]:
                    final_config['news_filter'] = True
                    logger.info("  Enabled News Filter flag (Timeframe <= H4)")
                
                # Save Best Result
                results.append({
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'bars_tested': full_bt['data_info']['bars_total'],
                    'trigger': final_config['trigger']['name'],
                    'confirmation': final_config['confirmation']['name'],
                    'baseline': final_config['baseline']['name'],
                    'volume': final_config['volume']['name'],
                    'exit': best_is_result['exit_opt']['name'],
                    'exit_params': best_is_result['exit_opt']['params'],
                    'news_filter': final_config.get('news_filter', False),
                    'trades': full_metrics['total_trades'],
                    'win_rate': full_metrics['win_rate'],
                    'total_pips': full_metrics['total_pips'],
                    'profit_factor': full_metrics['profit_factor'],
                    'max_drawdown_pct': full_metrics['max_drawdown_pct'],
                    'sharpe_ratio': full_metrics['sharpe_ratio'],
                    'pl_percent': full_metrics.get('return_pct', 0.0),
                    'drawdown': full_metrics['max_drawdown_pct'],
                    'os_pips': os_metrics['total_pips'],
                    'os_win_rate': os_metrics['win_rate'],
                    'mc_risk_of_ruin': mc_results['risk_of_ruin'],
                    'mc_max_dd_95': mc_results['max_drawdown_95pct']
                })
                
            except Exception as e:
                logger.error(f"  Error during validation for {symbol}: {e}")

    finally:
        client.disconnect()
    
    # Save results
    output = {
        'generated': datetime.now().isoformat(),
        'source': str(candidates_file),
        'timeframe': timeframe,
        'config': {
            'is_ratio': IS_RATIO,
            'mc_iterations': 1000
        },
        'total_strategies': len(strategies),
        'strategies_passed': len(results),
        'results': sorted(results, key=lambda x: x['total_pips'], reverse=True)
    }

    
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2)
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("BATCH BACKTEST & EXIT OPTIMIZATION COMPLETE")
    logger.info("=" * 80)
    logger.info(f"Strategies optimized: {len(results)}/{len(strategies)}")
    
    if results:
        # Top 5
        logger.info("\nTop 5 by Total Pips:")
        for r in output['results'][:5]:
            logger.info(f"  {r['symbol']} ({r['trigger']}/{r['exit']}): {r['total_pips']:.1f} pips, PF: {r['profit_factor']:.2f}")
    
    logger.info(f"\nResults saved to: {output_file}")
    return output


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Batch backtest discovery candidates")
    parser.add_argument('--timeframe', type=str, required=True, help='H1, H4, or D1')
    parser.add_argument('--bars', type=int, default=5000, help='Number of bars to backtest')
    parser.add_argument('--candidates', type=str, default=None, help='Specific candidates file path')
    parser.add_argument('--output', type=str, default=None, help='Specific output report file path')
    parser.add_argument('--trail-mult', type=float, default=1.0, help='ATR multiplier for trailing stop (default: 1.0)')
    parser.add_argument('--no-trailing', action='store_true', help='Disable trailing stop, use exit indicator instead')
    args = parser.parse_args()
    
    tf = args.timeframe
    base_path = Path(__file__).parent
    
    if args.candidates:
        candidates_file = Path(args.candidates)
    else:
        candidates_file = base_path / "candidates" / f"discovery_candidates_{tf}.json"

    if args.output:
        output_file = Path(args.output)
    else:
        output_file = base_path / "reports" / f"backtest_results_{tf}.json"
    
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Trailing stop config
    trail_mult = getattr(args, 'trail_mult', 1.0)
    use_trailing = not getattr(args, 'no_trailing', False)

    run_batch_backtest(str(candidates_file), str(output_file), args.bars,
                       trail_mult=trail_mult, use_trailing=use_trailing)
