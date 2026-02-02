"""
Walk-Forward Analysis Script
Runs rolling window walk-forward analysis to detect strategy overfitting and validate robustness
"""
import sys
import json
import logging
import argparse
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Optional

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent)) # Project Root (for execution module)
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from backtesting.walk_forward import WalkForwardAnalyzer
from backtesting.slippage_models import create_slippage_model
from DiscoveryEngine.utils.atomic_file import atomic_write_json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def create_slippage_model_from_config(backtest_config: dict) -> Optional:
    """Create slippage model from backtest config.

    Args:
        backtest_config: Backtest configuration dict containing slippage_pips

    Returns:
        SlippageModel instance if slippage_pips > 0, None otherwise
    """
    slippage_pips = backtest_config.get('slippage_pips', 0)

    # If no slippage configured, return None (no slippage)
    if not slippage_pips or slippage_pips <= 0:
        return None

    # Create fixed slippage model from slippage_pips value
    slippage_config = {
        'model': 'fixed',
        'enabled': True,
        'fixed_pips': slippage_pips
    }

    return create_slippage_model(slippage_config)


def run_walk_forward_analysis(config_path: str = None, args: argparse.Namespace = None):
    """Execute walk-forward analysis"""
    logger.info("="*80)
    logger.info("STRATEGY FACTORY - WALK-FORWARD ANALYSIS")
    logger.info("="*80)

    # Defaults
    config = {
        "walk_forward": {
            "train_size_bars": 4320,
            "test_size_bars": 1440,
            "step_size_bars": 720,
            "min_windows": 3
        },
        "backtest": {
            "symbol": "EURUSD",
            "timeframe": "H1",
            "bars": 10000,
            "initial_balance": 10000
        },
        "strategy": {
            "trix_period": 14,
            "aroon_period": 14,
            "atr_period": 14,
            "ema_period": 200,
            "atr_multiplier": 2.0,
            "max_hold_candles": 20
        }
    }

    # Load from file if provided
    if config_path:
        try:
            with open(config_path, 'r') as f:
                loaded_conf = json.load(f)
                if 'walk_forward' in loaded_conf:
                    config['walk_forward'].update(loaded_conf['walk_forward'])
                if 'backtest' in loaded_conf:
                    config['backtest'].update(loaded_conf['backtest'])
                if 'strategy' in loaded_conf:
                    config['strategy'].update(loaded_conf['strategy'])
                logger.info(f"Loaded configuration from {config_path}")
        except Exception as e:
            logger.error(f"Failed to load config file: {e}")
            return

    # Override with CLI args if provided
    if args:
        if args.symbol:
            config['backtest']['symbol'] = args.symbol
        if args.timeframe:
            config['backtest']['timeframe'] = args.timeframe
        if args.bars:
            config['backtest']['bars'] = args.bars
        if args.train_bars:
            config['walk_forward']['train_size_bars'] = args.train_bars
        if args.test_bars:
            config['walk_forward']['test_size_bars'] = args.test_bars
        if args.step_bars:
            config['walk_forward']['step_size_bars'] = args.step_bars

    # Extract Walk-Forward Config
    wf_conf = config['walk_forward']
    train_bars = wf_conf['train_size_bars']
    test_bars = wf_conf['test_size_bars']
    step_bars = wf_conf['step_size_bars']
    min_windows = wf_conf.get('min_windows', 3)

    # Check for dry-run mode
    dry_run = args.dry_run if args and hasattr(args, 'dry_run') else False

    # Extract Backtest Config
    b_conf = config['backtest']
    symbol = b_conf['symbol']
    timeframe = b_conf['timeframe']
    bars = b_conf['bars']
    initial_balance = b_conf['initial_balance']

    # Create slippage model from config
    slippage_model = create_slippage_model_from_config(b_conf)
    if slippage_model:
        logger.info(f"Slippage Model: {type(slippage_model).__name__} ({b_conf.get('slippage_pips', 0)} pips)")
    else:
        logger.info("Slippage Model: Disabled")

    # Extract Strategy Config
    s_conf = config['strategy']

    logger.info(f"Configuration:")
    logger.info(f"  Symbol: {symbol} ({timeframe})")
    logger.info(f"  Total Bars: {bars}")
    logger.info(f"  Walk-Forward Windows:")
    logger.info(f"    Train Size: {train_bars} bars")
    logger.info(f"    Test Size: {test_bars} bars")
    logger.info(f"    Step Size: {step_bars} bars")
    logger.info(f"    Min Windows: {min_windows}")

    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5")
        return

    try:
        # Get data
        logger.info(f"\nFetching {bars} bars of {symbol} {timeframe}...")
        all_data = client.get_price_data(symbol, timeframe, count=bars)

        if all_data is None:
            logger.error("Failed to fetch data")
            return

        logger.info(f"Data Loaded: {len(all_data)} bars")

        # Initialize Walk-Forward Analyzer
        analyzer = WalkForwardAnalyzer(
            train_size_bars=train_bars,
            test_size_bars=test_bars,
            step_bars=step_bars,
            min_windows=min_windows
        )

        # Validate data sufficiency
        is_sufficient, message = analyzer.validate_data_sufficiency(len(all_data))
        if not is_sufficient:
            logger.error(f"\nInsufficient data: {message}")
            return

        logger.info(f"\n{message}")

        # Generate windows preview
        windows = analyzer.generate_windows(len(all_data))
        logger.info(f"Generated {len(windows)} walk-forward windows")

        if len(windows) > 0:
            logger.info(f"  Window 1: Train [0:{windows[0]['train_end']}] | Test [{windows[0]['test_start']}:{windows[0]['test_end']}]")
            if len(windows) > 1:
                logger.info(f"  Window {len(windows)}: Train [{windows[-1]['train_start']}:{windows[-1]['train_end']}] | Test [{windows[-1]['test_start']}:{windows[-1]['test_end']}]")

        # If dry-run mode, exit after validation
        if dry_run:
            logger.info("\n" + "="*80)
            logger.info("DRY-RUN MODE - Configuration validated successfully")
            logger.info("Walk-forward analysis setup complete")
            logger.info("="*80)
            return

        # Create strategy instance
        strategy_params = {
            'trix_period': s_conf['trix_period'],
            'aroon_period': s_conf['aroon_period'],
            'atr_period': s_conf['atr_period'],
            'ema_period': s_conf['ema_period'],
            'atr_multiplier': s_conf['atr_multiplier'],
            'max_hold_candles': s_conf['max_hold_candles']
        }

        logger.info(f"\nStrategy Parameters:")
        for key, value in strategy_params.items():
            logger.info(f"  {key}: {value}")

        # Run Walk-Forward Analysis
        logger.info("\n" + "="*80)
        logger.info("RUNNING WALK-FORWARD ANALYSIS")
        logger.info("="*80)

        results = analyzer.run(
            data=all_data,
            strategy_class=TrixAroonEmaStrategy,
            strategy_params=strategy_params,
            initial_balance=initial_balance,
            slippage_model=slippage_model
        )

        if not results.get('success'):
            logger.error(f"\nWalk-forward analysis failed: {results.get('error', 'Unknown error')}")
            return

        # Display Results
        logger.info("\n" + "="*80)
        logger.info("WALK-FORWARD RESULTS")
        logger.info("="*80)

        agg_metrics = results['aggregate_metrics']
        degradation = results['degradation_analysis']

        logger.info(f"\nAggregate Metrics ({agg_metrics['num_windows']} windows):")
        logger.info(f"  Total Profit: ${agg_metrics['total_profit']:.2f}")
        logger.info(f"  Avg Profit/Window: ${agg_metrics['avg_profit']:.2f} ± ${agg_metrics['std_profit']:.2f}")
        logger.info(f"  Median Profit: ${agg_metrics['median_profit']:.2f}")
        logger.info(f"  Best Window: ${agg_metrics['best_window_profit']:.2f}")
        logger.info(f"  Worst Window: ${agg_metrics['worst_window_profit']:.2f}")
        logger.info(f"  Avg Win Rate: {agg_metrics['avg_win_rate']:.2%} ± {agg_metrics['std_win_rate']:.2%}")
        logger.info(f"  Median Win Rate: {agg_metrics['median_win_rate']:.2%}")
        logger.info(f"  Profitable Windows: {agg_metrics['profitable_windows']}/{agg_metrics['num_windows']} ({agg_metrics['profitable_window_pct']:.1%})")

        logger.info(f"\nDegradation Analysis:")
        logger.info(f"  Trend: {degradation['trend'].upper()}")
        logger.info(f"  First Half Avg: ${degradation['first_half_avg']:.2f}")
        logger.info(f"  Second Half Avg: ${degradation['second_half_avg']:.2f}")
        logger.info(f"  Change: {degradation['degradation_pct']:.1%}")

        if degradation['has_degradation']:
            logger.warning(f"  ⚠️  {degradation['message']}")
        else:
            logger.info(f"  ✓ {degradation['message']}")

        # Window-by-window breakdown
        logger.info("\n" + "-"*80)
        logger.info("WINDOW-BY-WINDOW BREAKDOWN")
        logger.info("-"*80)

        for window_result in results['window_results']:
            window_id = window_result['window_id']
            metrics = window_result['test_metrics']
            window = window_result['window']

            logger.info(f"\nWindow {window_id}:")
            logger.info(f"  Train: [{window['train_start']}:{window['train_end']}] ({window['train_size']} bars)")
            logger.info(f"  Test: [{window['test_start']}:{window['test_end']}] ({window['test_size']} bars)")
            logger.info(f"  Profit: ${metrics.get('total_profit', 0):.2f}")
            logger.info(f"  Win Rate: {metrics.get('win_rate', 0):.2%}")
            logger.info(f"  Trades: {metrics.get('total_trades', 0)}")
            logger.info(f"  Profit Factor: {metrics.get('profit_factor', 0):.2f}")

        # Save Results
        output_dir = Path(__file__).parent / "reports"
        output_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        output_file = output_dir / f"walk_forward_{symbol}_{timeframe}_{timestamp}.json"
        atomic_write_json(output_file, results, indent=2, default=str)

        logger.info(f"\n{'='*80}")
        logger.info(f"Results saved to: {output_file}")
        logger.info(f"{'='*80}")

    finally:
        client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run walk-forward analysis on trading strategies",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_walk_forward.py --config ../config/walk_forward.json
  python run_walk_forward.py --symbol EURUSD.sim --timeframe H1 --train-bars 500 --test-bars 200
  python run_walk_forward.py --symbol BTCUSD.sim --timeframe H4 --bars 5000 --dry-run
        """
    )

    parser.add_argument("--config", help="Path to walk-forward config JSON file")
    parser.add_argument("--symbol", help="Symbol to test (e.g., EURUSD.sim)")
    parser.add_argument("--timeframe", help="Timeframe (e.g., H1, H4, D1)")
    parser.add_argument("--bars", type=int, help="Total number of bars to fetch")
    parser.add_argument("--train-bars", type=int, help="Training window size in bars")
    parser.add_argument("--test-bars", type=int, help="Test window size in bars")
    parser.add_argument("--step-bars", type=int, help="Step size in bars")
    parser.add_argument("--dry-run", action="store_true", help="Validate configuration and setup without running full analysis")

    args = parser.parse_args()

    run_walk_forward_analysis(args.config, args)
