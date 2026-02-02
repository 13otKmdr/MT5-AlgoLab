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

def build_portfolio_config(backtest_file: str, output_dir: str, rebalancing_config: dict = None):
    """Select best strategies and build portfolio config

    Args:
        backtest_file: Path to backtest_results.json
        output_dir: Output directory for portfolio config
        rebalancing_config: Optional rebalancing settings dict
    """
    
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
            logger.warning(f"Skipping {symbol}: Best strategy has negative pips ({best['total_pips']:.1f})")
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

    # Add rebalancing configuration if provided
    if rebalancing_config:
        final_json["rebalancing"] = rebalancing_config
        logger.info(f"Rebalancing configuration included: {rebalancing_config.get('trigger_type', 'manual')}")
    
    with open(output_path, 'w') as f:
        json.dump(final_json, f, indent=2)
        
    logger.info(f"Saved portfolio config to {output_path}")
    logger.info(f"Total Strategies: {len(final_portfolio_config)}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="Build portfolio configuration from backtest results"
    )
    parser.add_argument('--backtest', required=True, help="Path to backtest_results.json")
    parser.add_argument('--output', required=True, help="Output directory")

    # Rebalancing configuration arguments
    parser.add_argument('--enable-rebalance', action='store_true',
                        help="Enable rebalancing in portfolio config")
    parser.add_argument('--rebalance-trigger', choices=['manual', 'scheduled', 'threshold'],
                        default='manual', help="Rebalancing trigger type")
    parser.add_argument('--rebalance-interval-hours', type=int, default=168,
                        help="Hours between scheduled rebalancing (default: 168 = weekly)")
    parser.add_argument('--min-weight-change', type=float, default=0.05,
                        help="Minimum weight change to trigger rebalancing (default: 0.05 = 5%%)")
    parser.add_argument('--max-single-strategy-weight', type=float, default=0.30,
                        help="Maximum allocation to single strategy (default: 0.30 = 30%%)")
    parser.add_argument('--correlation-penalty-weight', type=float, default=0.2,
                        help="Weight for correlation penalty (default: 0.2)")
    parser.add_argument('--performance-weight', type=float, default=0.8,
                        help="Weight for performance score (default: 0.8)")
    parser.add_argument('--min-trades-for-rebalance', type=int, default=20,
                        help="Minimum trades before including in rebalancing (default: 20)")
    parser.add_argument('--rebalance-log-dir', default='output/rebalancing_logs',
                        help="Directory for rebalancing logs (default: output/rebalancing_logs)")

    args = parser.parse_args()

    # Build rebalancing config if enabled
    rebalancing_config = None
    if args.enable_rebalance:
        rebalancing_config = {
            "enabled": True,
            "trigger_type": args.rebalance_trigger,
            "interval_hours": args.rebalance_interval_hours,
            "min_weight_change": args.min_weight_change,
            "max_single_strategy_weight": args.max_single_strategy_weight,
            "correlation_penalty_weight": args.correlation_penalty_weight,
            "performance_weight": args.performance_weight,
            "min_trades_for_rebalance": args.min_trades_for_rebalance,
            "log_dir": args.rebalance_log_dir
        }

    build_portfolio_config(args.backtest, args.output, rebalancing_config)
