"""
Analyze News Impact on Strategy Performance
Runs backtests with and without news filter to compare performance metrics.

Usage:
    python execution/analyze_news_impact.py --config DiscoveryEngine/config/example_with_news_filter.json --symbol EURUSD --timeframe H1 --start-date 2024-01-01 --end-date 2024-01-31
    python execution/analyze_news_impact.py --symbol EURUSD --timeframe H1 --start-date 2024-01-01 --end-date 2024-01-31
"""
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, Optional

# Add user site-packages for pandas/numpy if installed with --user
user_site = r'C:\Users\Administrator\AppData\Roaming\Python\Python311\site-packages'
if user_site not in sys.path:
    sys.path.insert(0, user_site)

# Add parent directories to path FIRST (before any imports that need them)
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd

from bridge.mt5_client import MT5Client
from bridge.historical_data_loader import HistoricalDataLoader

try:
    from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
    from StrategyFactory.backtesting.engine import BacktestEngine
except ImportError:
    # Use full path if relative import fails
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy
    from StrategyFactory.backtesting.engine import BacktestEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'  # Simplified format for reporting
)
logger = logging.getLogger("NewsImpactAnalyzer")

PROJECT_ROOT = Path(__file__).parent.parent


def load_config(config_path: Optional[str]) -> Optional[Dict]:
    """Load strategy configuration from JSON file."""
    if not config_path:
        return None

    config_file = Path(config_path)
    if not config_file.exists():
        logger.error(f"Config file not found: {config_file}")
        return None

    try:
        with open(config_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        return None


def get_default_strategy_config() -> Dict:
    """Get default strategy configuration for testing."""
    return {
        "baseline": {"name": "EMA", "params": [200]},
        "trigger": {
            "name": "CCI",
            "params": [14],
            "signal_type": "cross_zero"
        },
        "confirmation": {
            "name": "TRIX",
            "params": [14],
            "signal_type": "cross_zero"
        },
        "volume": {"name": "ATR", "params": [14]},
        "exit": {"name": "TRIX", "params": [14]},
        "atr_period": 14,
        "atr_multiplier": 1.5,
        "max_hold": 50
    }


def load_price_data(symbol: str, timeframe: str, start_date: str, end_date: str,
                    use_historical: bool = True) -> Optional[pd.DataFrame]:
    """
    Load price data for backtesting.

    Args:
        symbol: Trading symbol
        timeframe: Timeframe (H1, H4, D1)
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        use_historical: Use CSV historical data if available

    Returns:
        DataFrame with OHLCV data or None if not found
    """
    logger.info(f"Loading price data for {symbol} {timeframe} from {start_date} to {end_date}")

    # Try historical data loader first (faster, works offline)
    if use_historical:
        try:
            hist_loader = HistoricalDataLoader("data/historical")
            df = hist_loader.load_csv(symbol, timeframe,
                                     pd.Timestamp(start_date),
                                     pd.Timestamp(end_date))
            if df is not None and len(df) > 0:
                logger.info(f"Loaded {len(df)} bars from historical CSV")
                return df
        except Exception as e:
            logger.warning(f"Historical data loader failed: {e}")

    # Fallback to MT5
    try:
        mt5_client = MT5Client(host="localhost", port=5555, timeout=5000)
        mt5_client.connect()

        df = mt5_client.get_price_data(
            symbol=symbol,
            timeframe=timeframe,
            start_date=start_date,
            end_date=end_date
        )

        mt5_client.disconnect()

        if df is not None and len(df) > 0:
            logger.info(f"Loaded {len(df)} bars from MT5")
            return df
        else:
            logger.error("No data received from MT5")
            return None

    except Exception as e:
        logger.error(f"MT5 data loading failed: {e}")
        return None


def run_backtest(strategy_config: Dict, price_data: pd.DataFrame,
                 news_filter_enabled: bool) -> Dict:
    """
    Run a single backtest with specified news filter setting.

    Args:
        strategy_config: Strategy configuration
        price_data: Historical price data
        news_filter_enabled: Whether to enable news filter

    Returns:
        Dictionary with backtest results
    """
    # Copy config and set news filter
    config = strategy_config.copy()
    config['news_filter'] = news_filter_enabled

    # Create strategy
    strategy = DynamicNNFXStrategy(config)

    # Create backtest engine
    engine = BacktestEngine(
        strategy=strategy,
        initial_balance=10000,
        lot_size=0.01,
        trail_mult=1.0,
        use_trailing=True
    )

    # Run backtest (skip warmup period)
    warmup = 200
    result = engine.run(price_data, start_index=warmup)

    # Extract key metrics
    metrics = result.get('metrics', {})

    return {
        'news_filter_enabled': news_filter_enabled,
        'total_trades': metrics.get('total_trades', 0),
        'win_rate': metrics.get('win_rate', 0.0),
        'profit_factor': metrics.get('profit_factor', 0.0),
        'total_return': metrics.get('total_return_pct', 0.0),
        'sharpe_ratio': metrics.get('sharpe_ratio', 0.0),
        'max_drawdown': metrics.get('max_drawdown_pct', 0.0),
        'final_balance': result.get('final_balance', 10000),
        'entries_blocked_by_news': metrics.get('entries_blocked_by_news', 0),
        'raw_result': result
    }


def print_comparison(results_without_filter: Dict, results_with_filter: Dict):
    """Print comparison report between two backtest results."""
    print("\n" + "="*70)
    print("NEWS FILTER IMPACT ANALYSIS")
    print("="*70)

    print("\n[Backtest Configuration]")
    print(f"  Initial Balance: $10,000")
    print(f"  Position Size:    0.01 lots")
    print(f"  Exit Method:      ATR Trailing Stop (1.0x)")

    print("\n[Performance Comparison]")
    print(f"  {'Metric':<25} | {'Without Filter':<20} | {'With Filter':<20} | {'Difference':<15}")
    print(f"  {'-'*25}-|-{'-'*20}-|-{'-'*20}-|-{'-'*15}")

    # Trade Count
    trades_no = results_without_filter['total_trades']
    trades_yes = results_with_filter['total_trades']
    trades_diff = trades_yes - trades_no
    trades_diff_pct = (trades_diff / trades_no * 100) if trades_no > 0 else 0
    print(f"  {'Total Trades':<25} | {trades_no:<20} | {trades_yes:<20} | {trades_diff:+d} ({trades_diff_pct:+.1f}%)")

    # Win Rate
    wr_no = results_without_filter['win_rate'] * 100
    wr_yes = results_with_filter['win_rate'] * 100
    wr_diff = wr_yes - wr_no
    print(f"  {'Win Rate':<25} | {wr_no:<20.2f}% | {wr_yes:<20.2f}% | {wr_diff:+.2f}%")

    # Profit Factor
    pf_no = results_without_filter['profit_factor']
    pf_yes = results_with_filter['profit_factor']
    pf_diff = pf_yes - pf_no
    print(f"  {'Profit Factor':<25} | {pf_no:<20.2f} | {pf_yes:<20.2f} | {pf_diff:+.2f}")

    # Total Return
    ret_no = results_without_filter['total_return']
    ret_yes = results_with_filter['total_return']
    ret_diff = ret_yes - ret_no
    print(f"  {'Total Return':<25} | {ret_no:<20.2f}% | {ret_yes:<20.2f}% | {ret_diff:+.2f}%")

    # Sharpe Ratio
    sr_no = results_without_filter['sharpe_ratio']
    sr_yes = results_with_filter['sharpe_ratio']
    sr_diff = sr_yes - sr_no
    print(f"  {'Sharpe Ratio':<25} | {sr_no:<20.2f} | {sr_yes:<20.2f} | {sr_diff:+.2f}")

    # Max Drawdown
    dd_no = results_without_filter['max_drawdown']
    dd_yes = results_with_filter['max_drawdown']
    dd_diff = dd_yes - dd_no
    print(f"  {'Max Drawdown':<25} | {dd_no:<20.2f}% | {dd_yes:<20.2f}% | {dd_diff:+.2f}%")

    # Final Balance
    bal_no = results_without_filter['final_balance']
    bal_yes = results_with_filter['final_balance']
    bal_diff = bal_yes - bal_no
    print(f"  {'Final Balance':<25} | ${bal_no:<20.2f} | ${bal_yes:<20.2f} | ${bal_diff:+.2f}")

    print(f"\n[News Filter Statistics]")
    entries_blocked = results_with_filter['entries_blocked_by_news']
    print(f"  Entries Blocked by News:     {entries_blocked}")

    if entries_blocked > 0 and trades_no > 0:
        block_rate = (entries_blocked / (trades_no + entries_blocked)) * 100
        print(f"  Block Rate:                 {block_rate:.1f}% of potential entries")

    print(f"\n[Analysis]")
    # Provide interpretation
    if trades_diff < 0:
        print(f"  ✓ News filter reduced trade count by {abs(trades_diff_pct):.1f}%")
    else:
        print(f"  ⚠ News filter did not reduce trades")

    if wr_diff > 5:
        print(f"  ✓ Win rate improved significantly (+{wr_diff:.1f}%)")
    elif wr_diff > 0:
        print(f"  ✓ Win rate improved slightly (+{wr_diff:.1f}%)")
    elif wr_diff < -5:
        print(f"  ✗ Win rate decreased significantly ({wr_diff:.1f}%)")

    if pf_diff > 0.2:
        print(f"  ✓ Profit factor improved (+{pf_diff:.2f})")
    elif pf_diff < -0.2:
        print(f"  ✗ Profit factor decreased ({pf_diff:.2f})")

    if ret_diff > 5:
        print(f"  ✓ Total return improved (+{ret_diff:.1f}%)")
    elif ret_diff < -5:
        print(f"  ✗ Total return decreased ({ret_diff:.1f}%)")

    if dd_diff < 0:
        print(f"  ✓ Max drawdown reduced ({dd_diff:.1f}%)")
    elif dd_diff > 0:
        print(f"  ✗ Max drawdown increased (+{dd_diff:.1f}%)")

    # Overall recommendation
    print(f"\n[Recommendation]")
    if ret_diff > 0 and pf_diff > 0 and wr_diff > 0:
        print("  ✓ ENABLE news filter - improves all key metrics")
    elif ret_diff > 10 or pf_diff > 0.5:
        print("  ✓ Consider ENABLE news filter - significant improvement")
    elif ret_diff < -10 or pf_diff < -0.5:
        print("  ✗ Consider DISABLING news filter - hurts performance")
    else:
        print("  ⚠ News filter has minimal impact - use based on trading preferences")

    print("="*70 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Analyze news filter impact on strategy performance"
    )
    parser.add_argument(
        '--config',
        type=str,
        help='Path to strategy configuration JSON file'
    )
    parser.add_argument(
        '--symbol',
        type=str,
        required=True,
        help='Trading symbol (e.g., EURUSD, GBPUSD)'
    )
    parser.add_argument(
        '--timeframe',
        type=str,
        default='H1',
        choices=['M1', 'M5', 'M15', 'M30', 'H1', 'H4', 'D1'],
        help='Timeframe (default: H1)'
    )
    parser.add_argument(
        '--start-date',
        type=str,
        required=True,
        help='Start date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--end-date',
        type=str,
        required=True,
        help='End date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--use-mt5',
        action='store_true',
        help='Use MT5 for data instead of historical CSV'
    )
    parser.add_argument(
        '--news-hours-before',
        type=int,
        default=2,
        help='Hours before news to avoid (default: 2)'
    )
    parser.add_argument(
        '--news-hours-after',
        type=int,
        default=2,
        help='Hours after news to avoid (default: 2)'
    )

    args = parser.parse_args()

    # Load or create strategy configuration
    strategy_config = load_config(args.config)
    if strategy_config is None:
        logger.info("Using default strategy configuration")
        strategy_config = get_default_strategy_config()

    # Add news filter parameters
    strategy_config['news_hours_before'] = args.news_hours_before
    strategy_config['news_hours_after'] = args.news_hours_after

    # Load price data
    price_data = load_price_data(
        args.symbol,
        args.timeframe,
        args.start_date,
        args.end_date,
        use_historical=not args.use_mt5
    )

    if price_data is None or len(price_data) == 0:
        logger.error("Failed to load price data")
        return

    # Run backtest WITHOUT news filter
    logger.info("\n" + "="*70)
    logger.info("Running backtest WITHOUT news filter...")
    logger.info("="*70)
    results_without = run_backtest(strategy_config, price_data, news_filter_enabled=False)

    # Run backtest WITH news filter
    logger.info("\n" + "="*70)
    logger.info("Running backtest WITH news filter...")
    logger.info("="*70)
    results_with = run_backtest(strategy_config, price_data, news_filter_enabled=True)

    # Print comparison
    print_comparison(results_without, results_with)


if __name__ == "__main__":
    main()
