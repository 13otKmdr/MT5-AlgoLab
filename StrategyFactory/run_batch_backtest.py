"""
Batch Backtest Runner for Discovery Candidates
Runs all discovery candidates through Strategy Factory backtest engine
"""
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# Debug: Print paths before modification
import os
print(f"DEBUG: __file__ = {__file__}", file=__import__('sys').stderr)
print(f"DEBUG: Path(__file__).parent = {Path(__file__).parent}", file=__import__('sys').stderr)
print(f"DEBUG: Path(__file__).parent.parent = {Path(__file__).parent.parent}", file=__import__('sys').stderr)
print(f"DEBUG: PYTHONPATH env var = {os.environ.get('PYTHONPATH', 'NOT SET')}", file=__import__('sys').stderr)

# Add to path - order matters for imports! Last insert(0) wins.
# We want: DiscoveryEngine, StrategyFactory, ProjectRoot
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent.parent))  # Project root
sys.path.insert(0, str(Path(__file__).parent))  # StrategyFactory (highest priority)

print(f"DEBUG: After sys.path modifications:", file=__import__('sys').stderr)
print(f"DEBUG: sys.path[0] = {sys.path[0]}", file=__import__('sys').stderr)
print(f"DEBUG: sys.path[1] = {sys.path[1]}", file=__import__('sys').stderr)
print(f"DEBUG: sys.path[2] = {sys.path[2]}", file=__import__('sys').stderr)

from bridge.mt5_client import MT5Client
from strategies.dynamic_strategy import DynamicNNFXStrategy
from backtesting.engine import BacktestEngine
from backtesting.robustness import MonteCarloSimulator
from backtesting.monte_carlo_advanced import AdvancedMonteCarlo
from backtesting.slippage_models import create_slippage_model

# Import generate_param_combinations directly from file to avoid namespace collision
import importlib.util
spec = importlib.util.spec_from_file_location("param_generator", Path(__file__).parent / "utils" / "param_generator.py")
param_generator_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(param_generator_module)
generate_param_combinations = param_generator_module.generate_param_combinations

from DiscoveryEngine.utils.atomic_file import atomic_write_json


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Debug: Print sys.path
logger.info(f"sys.path[0]: {sys.path[0]}")
logger.info(f"StrategyFactory in sys.path: {any('StrategyFactory' in p for p in sys.path)}")
for i, p in enumerate(sys.path[:5]):
    logger.info(f"  sys.path[{i}]: {p}")


def create_slippage_model_from_config(strategy_config, default_slippage_config):
    """Create slippage model from strategy config or default config.

    Args:
        strategy_config: Strategy configuration dict (may contain slippage section)
        default_slippage_config: Default slippage config to use if strategy doesn't have one

    Returns:
        SlippageModel instance if enabled, None otherwise
    """
    # Get slippage config from strategy or use default
    slippage_config = strategy_config.get('slippage', default_slippage_config)

    # If no config available, return None (no slippage)
    if not slippage_config:
        return None

    # Create slippage model if enabled
    if slippage_config.get('enabled', False):
        return create_slippage_model(slippage_config)
    else:
        return None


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

    # Count total exit parameter combinations
    total_exit_combos = sum(len(generate_param_combinations(e)) for e in exit_options)
    logger.info(f"Loaded {len(exit_options)} exit indicators with {total_exit_combos} total parameter combinations")

    # Load default slippage config (optional, can be overridden per strategy)
    slippage_config_path = Path(__file__).parent / "config" / "slippage_config.json"
    default_slippage_config = None
    if slippage_config_path.exists():
        with open(slippage_config_path, 'r') as f:
            slippage_data = json.load(f)
            # Get default model from config
            default_model_name = slippage_data.get('default_model', 'fixed')
            default_model = next((m for m in slippage_data['models'] if m['name'] == default_model_name), None)
            if default_model:
                default_slippage_config = {
                    'enabled': False,  # Disabled by default for backward compatibility
                    'model': default_model['name'],
                    'params': default_model['params']
                }
                logger.info(f"Loaded default slippage config: {default_model['name']} model (disabled by default)")
    else:
        logger.info(f"No slippage config found at {slippage_config_path}, slippage disabled")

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
            split_idx = int(len(full_data) * IS_RATIO)
            is_data = full_data.iloc[:split_idx].copy()
            os_data = full_data.iloc[split_idx:].copy()
            os_data.reset_index(drop=True, inplace=True)
            
            logger.info(f"  Split: IS={len(is_data)} bars, OS={len(os_data)} bars")
            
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
                        slippage_model = create_slippage_model_from_config(current_strat, default_slippage_config)
                        engine = BacktestEngine(strategy=strategy, initial_balance=10000, lot_size=0.01, slippage_model=slippage_model)
                        bt_result = engine.run(is_data)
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
                os_slippage_model = create_slippage_model_from_config(best_is_result['config'], default_slippage_config)
                os_engine = BacktestEngine(strategy=os_strategy, initial_balance=10000, lot_size=0.01, slippage_model=os_slippage_model)
                os_result = os_engine.run(os_data)
                os_metrics = os_result['metrics']
                
                if os_metrics['total_pips'] <= 0:
                    logger.warning(f"  FAILED OS Validation: {os_metrics['total_pips']:.1f} pips")
                    continue
                
                logger.info(f"  PASSED OS Validation: {os_metrics['total_pips']:.1f} pips, WR: {os_metrics['win_rate']:.1%}")

                # 3. Enhanced Monte Carlo Stress Test on COMBINED results
                full_strategy = DynamicNNFXStrategy(best_is_result['config'])
                full_slippage_model = create_slippage_model_from_config(best_is_result['config'], default_slippage_config)
                full_engine = BacktestEngine(strategy=full_strategy, initial_balance=10000, lot_size=0.01, slippage_model=full_slippage_model)
                full_bt = full_engine.run(full_data)
                full_metrics = full_bt['metrics']

                # Get trade profits for Enhanced MC
                trade_profits = [p['profit'] for p in full_bt['positions']]

                # Run enhanced Monte Carlo simulations
                robustness_results = AdvancedMonteCarlo.calculate_robustness_score(
                    trade_profits, iterations=1000, initial_balance=10000.0
                )
                shuffle_results = AdvancedMonteCarlo.trade_shuffle_with_ci(
                    trade_profits, iterations=1000, initial_balance=10000.0
                )

                # Validation criteria: robustness score >= 40 or risk of ruin < 1%
                if (robustness_results['robustness_score'] < 40 and
                    robustness_results['overall_risk_of_ruin'] > 0.01):
                    logger.warning(
                        f"  FAILED Enhanced Monte Carlo: "
                        f"Robustness={robustness_results['robustness_score']:.0f}/100, "
                        f"RoR={robustness_results['overall_risk_of_ruin']:.1%}"
                    )
                    continue

                logger.info(
                    f"  PASSED Enhanced Monte Carlo: "
                    f"Robustness={robustness_results['robustness_score']:.0f}/100 "
                    f"({robustness_results['recommendation']}), "
                    f"RoR={robustness_results['overall_risk_of_ruin']:.1%}, "
                    f"MaxDD 95% CI={shuffle_results['max_dd_95pct_ci'][0]:.1%}-"
                    f"{shuffle_results['max_dd_95pct_ci'][1]:.1%}"
                )
                
                # 4. Final: Add News Filter for <= H4
                final_config = best_is_result['config'].copy()
                if timeframe in ["M1", "M5", "M15", "M30", "H1", "H4"]:
                    final_config['news_filter'] = True
                    logger.info("  Enabled News Filter flag (Timeframe <= H4)")
                
                # Save Best Result with Enhanced Monte Carlo Metrics
                results.append({
                    'symbol': symbol,
                    'timeframe': timeframe,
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
                    'os_pips': os_metrics['total_pips'],
                    'os_win_rate': os_metrics['win_rate'],
                    # Slippage Metrics
                    'slippage_enabled': full_slippage_model is not None,
                    'slippage_model': type(full_slippage_model).__name__ if full_slippage_model else None,
                    'total_slippage': full_metrics['total_slippage'],
                    'avg_slippage_per_trade': full_metrics['avg_slippage_per_trade'],
                    'slippage_impact_pct': full_metrics['slippage_impact_pct'],
                    # Enhanced Monte Carlo Metrics
                    'robustness_score': robustness_results['robustness_score'],
                    'robustness_recommendation': robustness_results['recommendation'],
                    'trade_shuffle_score': robustness_results['trade_shuffle_score'],
                    'equity_randomization_score': robustness_results['equity_randomization_score'],
                    'parameter_noise_score': robustness_results['parameter_noise_score'],
                    'mc_risk_of_ruin': robustness_results['overall_risk_of_ruin'],
                    'mc_max_dd_95_lower': shuffle_results['max_dd_95pct_ci'][0],
                    'mc_max_dd_95_upper': shuffle_results['max_dd_95pct_ci'][1],
                    'mc_max_dd_99_lower': shuffle_results['max_dd_99pct_ci'][0],
                    'mc_max_dd_99_upper': shuffle_results['max_dd_99pct_ci'][1],
                    'wc_drawdown_95pct': shuffle_results['max_dd_95pct_ci'][1],
                    'wc_drawdown_99pct': shuffle_results['max_dd_99pct_ci'][1],
                    'worst_max_drawdown': robustness_results['worst_max_drawdown'],
                    'median_profit': shuffle_results['median_profit']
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

    atomic_write_json(output_file, output, indent=2)
    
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
