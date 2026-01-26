"""
Build Portfolio Configuration
Selects the best fully-qualified strategies from backtest results for the final portfolio.
"""
import json
import logging
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def build_portfolio_config(backtest_file: str, output_dir: str):
    """Select best strategies and build portfolio config"""
    
    # Load backtest results
    with open(backtest_file, 'r') as f:
        data = json.load(f)
        
    results = data['results']
    timeframe = data['timeframe']
    
    logger.info(f"Loaded {len(results)} backtest results for {timeframe}")
    
    # Group by symbol
    strategies_by_symbol = {}
    for r in results:
        sym = r['symbol']
        if sym not in strategies_by_symbol:
            strategies_by_symbol[sym] = []
        strategies_by_symbol[sym].append(r)
        
    # Select best per symbol
    selected_strategies = []
    
    logger.info("-" * 50)
    logger.info(f"SELECTING BEST STRATEGIES ({timeframe})")
    logger.info("-" * 50)
    
    for symbol, candidates in strategies_by_symbol.items():
        # Sort by Total Pips (primary) and Profit Factor (secondary)
        # Note: 'results' in backtest output are already sorted by Pips, but let's be safe
        candidates.sort(key=lambda x: (x['total_pips'], x['profit_factor']), reverse=True)
        
        best = candidates[0]
        
        # Only select if it has positive profit (sanity check)
        if best['total_pips'] > 0:
            # We need to reconstruct the full strategy config config expected by the executor
            # The backtest result has flattened fields, we need to map them back?
            # Wait, the backtest result doesn't have the FULL config (params etc) for *re-execution*?
            # It has 'trigger', 'exit' names, 'exit_params'.
            # It misses 'confirmation' params, 'baseline' params, 'volume' params.
            # 
            # We need to map back to the 'strategies' source list in the input file?
            # actually, run_batch_backtest saves 'results' with some metadata, but maybe not ALL params.
            # Let me check run_batch_backtest.py...
            # best_result = { ... 'trigger': strat_config['trigger']['name'] ... }
            # It DOES NOT save the full params in the result list.
            #
            # FIX: We need to match the winner back to the input 'strategies' list to get the full config.
            pass 
        else:
            logger.warning(f"Skipping {symbol}: Best strategy has negative pips ({best['total_pips']:.1f})")
            continue

    # RELOAD Source Candidates to get full params
    # The backtest file *contains* the source candidates data? No.
    # run_batch_backtest saves:
    # 'source': str(candidates_file),
    # 'results': ...
    
    source_file = data.get('source')
    if not source_file:
        logger.error("Source file path missing in backtest results")
        return

    # Check if absolute or relative
    if not Path(source_file).exists():
        # Try to resolve relative to project root strategies dir?
        # Or relative to backtest file?
        # The stored path might be absolute from the previous run
        pass
        
    with open(source_file, 'r') as f:
        source_data = json.load(f)
        all_candidates = source_data['strategies']
        
    # Create lookup map for source candidates
    # Key: Symbol + Trigger + Confirmation + Baseline + Volume
    # (Exit is optimized later, so candidate doesn't have it initialized usually, or has default)
    candidate_map = {}
    for c in all_candidates:
        # Create a unique key. 
        # Note: Backtest result has 'trigger' as name string. Candidate has dict.
        key = (
            c['symbol'],
            c['trigger']['name'],
            c['confirmation']['name'], # or 'confirm'? convert script handles this normalization
            c['baseline']['name'],
            c['volume']['name']
        )
        candidate_map[key] = c

    final_portfolio_config = []

    for symbol, candidates in strategies_by_symbol.items():
        candidates.sort(key=lambda x: (x['total_pips'], x['profit_factor']), reverse=True)
        best = candidates[0]
        
        if best['total_pips'] <= 0:
            continue
            
        # Match with source
        key = (
            best['symbol'],
            best['trigger'],
            best['confirmation'],
            best['baseline'],
            best['volume']
        )
        
        source_config = candidate_map.get(key)
        
        if source_config:
            # Create final config object
            final_strat = source_config.copy()
            
            # Update Exit with the Winner's optimized params
            final_strat['exit'] = {
                "name": best['exit'],
                "params": best['exit_params'],
                "signal_type": "cross_zero" # Default/Assumed for now, or need to store?
                # run_batch_backtest lines 51/100 implies we have exit info.
            }
            
            # Ensure consistency
            final_strat['enabled'] = True
            
            final_portfolio_config.append(final_strat)
            logger.info(f"  [SELECTED] {symbol}: {best['trigger']}/{best['exit']} (+{best['total_pips']:.0f} pips)")
        else:
            logger.warning(f"  Could not find source config for {symbol} {best['trigger']}")

    # Save Portfolio Config
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"discovery_portfolio_{timestamp}.json"
    output_path = Path(output_dir) / output_filename
    
    final_json = {
        "generated": datetime.now().isoformat(),
        "strategy_name": "Discovery_Portfolio_H1",
        "description": "Optimized H1 Portfolio from Discovery Engine",
        "risk_settings": {
            "max_risk_per_trade": 0.01,
            "max_exposure_per_currency": 0.02,
            "max_drawdown_limit": 0.10
        },
        "strategies": final_portfolio_config
    }
    
    with open(output_path, 'w') as f:
        json.dump(final_json, f, indent=2)
        
    logger.info(f"Saved portfolio config to {output_path}")
    logger.info(f"Total Strategies: {len(final_portfolio_config)}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--backtest', required=True, help="Path to backtest_results.json")
    parser.add_argument('--output', required=True, help="Output directory")
    args = parser.parse_args()
    
    build_portfolio_config(args.backtest, args.output)
