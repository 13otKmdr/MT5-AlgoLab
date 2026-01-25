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


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def run_batch_backtest(candidates_file: str, output_file: str, bars: int = 5000):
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
        
    logger.info(f"Loaded {len(exit_options)} exit options for optimization")

    results = []
    
    try:
        for i, strat_config in enumerate(strategies):
            symbol = strat_config['symbol']
            logger.info(f"\n[{i+1}/{len(strategies)}] {symbol} - {strat_config['trigger']['name']}")
            
            # Get price data once per symbol
            price_data = client.get_price_data(symbol, timeframe, bars)
            if price_data is None:
                logger.warning(f"  Failed to get data for {symbol}")
                continue
            
            best_result = None
            best_pips = float('-inf')
            
            # Optimize Exit
            for exit_opt in exit_options:
                # Inject exit config
                current_strat = strat_config.copy()
                current_strat['exit'] = exit_opt
                
                try:
                    # Initialize dynamic strategy
                    strategy = DynamicNNFXStrategy(current_strat)
                    
                    # Run backtest
                    engine = BacktestEngine(
                        strategy=strategy,
                        initial_balance=10000,
                        lot_size=0.01
                    )
                    
                    bt_result = engine.run(price_data)
                    metrics = bt_result['metrics']
                    
                    if metrics['total_pips'] > best_pips:
                        best_pips = metrics['total_pips']
                        best_result = {
                            'symbol': symbol,
                            'timeframe': timeframe,
                            'trigger': strat_config['trigger']['name'],
                            'confirmation': strat_config['confirmation']['name'],
                            'baseline': strat_config['baseline']['name'],
                            'volume': strat_config['volume']['name'],
                            'exit': exit_opt['name'], # Save name
                            'exit_params': exit_opt['params'], # Save params
                            'trades': metrics['total_trades'],
                            'win_rate': metrics['win_rate'],
                            'total_pips': metrics['total_pips'],
                            'profit_factor': metrics['profit_factor'],
                            'max_drawdown_pct': metrics['max_drawdown_pct'],
                            'sharpe_ratio': metrics['sharpe_ratio'],
                            'discovery_score': strat_config.get('discovery_score', 0),
                            'discovery_win_rate': strat_config.get('discovery_win_rate', 0)
                        }
                        
                except Exception as e:
                    logger.error(f"  Error with exit {exit_opt['name']}: {e}")
                    continue
            
            if best_result:
                results.append(best_result)
                logger.info(f"  Best Exit: {best_result['exit']} | Pips: {best_result['total_pips']:.1f} | WR: {best_result['win_rate']:.1%}")
            else:
                logger.warning(f"  No successful backtests for {symbol} strategy")

    finally:
        client.disconnect()
    
    # Save results
    output = {
        'generated': datetime.now().isoformat(),
        'source': str(candidates_file),
        'timeframe': timeframe,
        'total_strategies': len(strategies),
        'strategies_processed': len(results),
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
    
    run_batch_backtest(str(candidates_file), str(output_file), args.bars)
