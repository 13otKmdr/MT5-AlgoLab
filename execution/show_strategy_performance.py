"""
Query and Display Strategy Performance History

Shows historical performance data, live vs backtest comparison, and degradation analysis.

Usage:
    python execution/show_strategy_performance.py --strategy-id 1
    python execution/show_strategy_performance.py --strategy-id 1 --days 90
    python execution/show_strategy_performance.py --strategy-id 1 --compare
    python execution/show_strategy_performance.py --strategy-id 1 --degradation
    python execution/show_strategy_performance.py --list-all
"""
import argparse
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.database.performance_db import StrategyPerformanceDB


def print_header(title: str):
    """Print formatted section header"""
    print("\n" + "="*70)
    print(title.upper())
    print("="*70)


def print_subheader(title: str):
    """Print formatted subsection header"""
    print(f"\n{title}")
    print("-"*70)


def format_number(value, decimals=2):
    """Format number for display"""
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}"


def format_percentage(value, decimals=1):
    """Format percentage for display"""
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}%"


def show_historical_performance(db: StrategyPerformanceDB, strategy_id: int, days: int, data_type: str):
    """Display historical performance data"""
    print_header(f"Strategy Performance History - Last {days} Days")

    # Get historical data
    records = db.get_historical_performance(
        strategy_id=strategy_id,
        days=days,
        data_type=data_type
    )

    if not records:
        print(f"\nNo {data_type} found for strategy {strategy_id} in the last {days} days")
        return

    # Display summary
    print(f"\nData Type: {data_type.capitalize()}")
    print(f"Records Found: {len(records)}")
    print(f"Strategy ID: {strategy_id}")

    if records:
        strategy_name = records[0].get('strategy_name', 'Unknown')
        symbol = records[0].get('symbol', 'N/A')
        timeframe = records[0].get('timeframe', 'N/A')
        print(f"Strategy: {strategy_name}")
        print(f"Symbol: {symbol} | Timeframe: {timeframe}")

    # Display table header
    date_col = 'snapshot_date' if data_type == 'snapshots' else 'backtest_date'
    print_subheader("Performance Records")
    print(f"{'Date':<12} | {'Trades':<7} | {'Win Rate':<9} | {'Profit Factor':<13} | {'Expectancy':<10} | {'Sharpe':<7} | {'PnL':<10}")
    print("-"*100)

    # Display records
    for record in records[:20]:  # Show last 20 records
        date = record.get(date_col, 'N/A')[:10]  # Just the date part
        trades = record.get('total_trades', 0)
        win_rate = format_percentage(record.get('win_rate'))
        pf = format_number(record.get('profit_factor'))
        exp = format_number(record.get('expectancy'))
        sharpe = format_number(record.get('sharpe_ratio'))
        pnl = format_number(record.get('total_pnl'))

        print(f"{date:<12} | {trades:<7} | {win_rate:<9} | {pf:<13} | {exp:<10} | {sharpe:<7} | {pnl:<10}")

    if len(records) > 20:
        print(f"\n... and {len(records) - 20} more records")


def show_comparison(db: StrategyPerformanceDB, strategy_id: int):
    """Display live vs backtest comparison"""
    print_header("Live vs Backtest Comparison")

    # Get comparison data
    comparison = db.compare_live_vs_backtest(strategy_id)

    if not comparison:
        print(f"\nInsufficient data for comparison. Strategy {strategy_id} must have both live snapshots and backtest results.")
        return

    # Display strategy info
    print(f"\nStrategy: {comparison['strategy_name']}")
    print(f"Strategy ID: {comparison['strategy_id']}")

    # Display live performance
    live = comparison['live']
    print_subheader("Live Performance")
    print(f"  Date: {live.get('snapshot_date', 'N/A')[:10]}")
    print(f"  Total Trades: {live.get('total_trades', 0)}")
    print(f"  Win Rate: {format_percentage(live.get('win_rate'))}")
    print(f"  Profit Factor: {format_number(live.get('profit_factor'))}")
    print(f"  Expectancy: {format_number(live.get('expectancy'))}")
    print(f"  Sharpe Ratio: {format_number(live.get('sharpe_ratio'))}")
    print(f"  Max Drawdown: {format_percentage(live.get('max_drawdown_pct'))}")
    print(f"  Total PnL: {format_number(live.get('total_pnl'))}")

    # Display backtest performance
    backtest = comparison['backtest']
    print_subheader("Backtest Performance")
    print(f"  Date: {backtest.get('backtest_date', 'N/A')[:10]}")
    print(f"  Total Trades: {backtest.get('total_trades', 0)}")
    print(f"  Win Rate: {format_percentage(backtest.get('win_rate'))}")
    print(f"  Profit Factor: {format_number(backtest.get('profit_factor'))}")
    print(f"  Expectancy: {format_number(backtest.get('expectancy'))}")
    print(f"  Sharpe Ratio: {format_number(backtest.get('sharpe_ratio'))}")
    print(f"  Max Drawdown: {format_percentage(backtest.get('max_drawdown_pct'))}")
    print(f"  Total PnL: {format_number(backtest.get('total_pnl'))}")
    print(f"  IS Verified: {'✅' if backtest.get('is_isomorphic') else '❌'}")
    print(f"  OS Verified: {'✅' if backtest.get('is_os_verified') else '❌'}")
    print(f"  Monte Carlo Pass: {'✅' if backtest.get('monte_carlo_pass') else '❌'}")

    # Display comparison metrics
    comp = comparison['comparison']
    print_subheader("Performance Comparison")
    status = "⚠️ UNDERPERFORMING" if comp['is_underperforming'] else "✅ OUTPERFORMING"
    print(f"  Status: {status}")
    print(f"  Win Rate Difference: {format_percentage(comp.get('win_rate_diff'), 1)} (Live - Backtest)")
    print(f"  Profit Factor Difference: {format_number(comp.get('profit_factor_diff'))}")
    print(f"  Expectancy Difference: {format_number(comp.get('expectancy_diff'))}")
    print(f"  Trade Count Difference: {comp.get('total_trades_diff', 0):+d}")
    print(f"  Performance Ratio: {format_number(comp.get('performance_ratio'), 2)} (Live WR / Backtest WR)")

    # Display analysis
    print_subheader("Analysis")
    print(f"  {comparison['analysis']}")


def show_degradation(db: StrategyPerformanceDB, strategy_id: int, lookback: int, window: int):
    """Display degradation analysis"""
    print_header(f"Strategy Degradation Analysis - {lookback} Day Lookback")

    # Get degradation analysis
    analysis = db.detect_degradation(
        strategy_id=strategy_id,
        lookback_days=lookback,
        rolling_window=window
    )

    if not analysis:
        print(f"\nInsufficient data for degradation detection. Strategy {strategy_id} needs at least {window} data points.")
        return

    # Display strategy info
    print(f"\nStrategy: {analysis['strategy_name']}")
    print(f"Strategy ID: {analysis['strategy_id']}")

    # Display analysis period
    period = analysis['analysis_period']
    print_subheader("Analysis Parameters")
    print(f"  Lookback Period: {period['lookback_days']} days")
    print(f"  Rolling Window: {period['rolling_window']} days")
    print(f"  Data Points Analyzed: {period['data_points']}")
    date_range = period.get('date_range', {})
    if date_range.get('start') and date_range.get('end'):
        print(f"  Date Range: {date_range['start'][:10]} to {date_range['end'][:10]}")

    # Display baseline vs recent
    print_subheader("Performance Comparison")
    baseline = analysis['baseline']
    recent = analysis['recent']
    print(f"  {'Metric':<20} | {'Baseline':<12} | {'Recent':<12} | {'Change':<12}")
    print("-"*65)
    print(f"  {'Sharpe Ratio':<20} | {format_number(baseline.get('sharpe_ratio'), 3):<12} | {format_number(recent.get('sharpe_ratio'), 3):<12} | {format_number(analysis['metrics']['sharpe_ratio_change'], 3):<12}")
    print(f"  {'Win Rate':<20} | {format_percentage(baseline.get('win_rate')):<12} | {format_percentage(recent.get('win_rate')):<12} | {format_percentage(analysis['metrics']['win_rate_change'], 1):<12}")

    # Display degradation status
    metrics = analysis['metrics']
    print_subheader("Degradation Status")
    status = "🚨 DEGRADATION DETECTED" if analysis['degradation_detected'] else "✅ NO DEGRADATION"
    print(f"  {status}")
    print(f"  Sharpe Decline: {format_percentage(metrics['sharpe_decline_pct'], 1)}")
    print(f"  Win Rate Decline: {format_percentage(metrics['win_rate_decline_pct'], 1)}")

    # Display alerts
    print_subheader("Alerts")
    for alert in analysis['alerts']:
        print(f"  {alert}")

    # Display recommendations
    print_subheader("Recommendations")
    for rec in analysis['recommendations']:
        print(f"  {rec}")


def list_all_strategies(db: StrategyPerformanceDB):
    """List all strategies in the database"""
    print_header("All Strategies in Database")

    try:
        # Get unique strategies from snapshots
        db.cursor.execute("""
            SELECT DISTINCT strategy_id, strategy_name, symbol, timeframe,
                   MAX(snapshot_date) as last_snapshot
            FROM strategy_snapshots
            GROUP BY strategy_id, strategy_name, symbol, timeframe
            ORDER BY strategy_id
        """)

        snapshot_strategies = db.cursor.fetchall()

        # Get unique strategies from backtests
        db.cursor.execute("""
            SELECT DISTINCT strategy_id, strategy_name, symbol, timeframe,
                   MAX(backtest_date) as last_backtest
            FROM backtest_results
            GROUP BY strategy_id, strategy_name, symbol, timeframe
            ORDER BY strategy_id
        """)

        backtest_strategies = db.cursor.fetchall()

        if not snapshot_strategies and not backtest_strategies:
            print("\nNo strategies found in database")
            return

        # Combine and display
        all_ids = set()
        if snapshot_strategies:
            all_ids.update([row[0] for row in snapshot_strategies])
        if backtest_strategies:
            all_ids.update([row[0] for row in backtest_strategies])

        print(f"\nTotal Strategies: {len(all_ids)}")
        print_subheader("Strategy List")
        print(f"{'ID':<5} | {'Name':<30} | {'Symbol':<10} | {'TF':<5} | {'Last Snapshot':<12} | {'Last Backtest':<12}")
        print("-"*100)

        for strat_id in sorted(all_ids):
            # Find in snapshots
            snap_data = next((row for row in snapshot_strategies if row[0] == strat_id), None)
            # Find in backtests
            back_data = next((row for row in backtest_strategies if row[0] == strat_id), None)

            # Use data from whichever exists
            if snap_data:
                name = snap_data[1]
                symbol = snap_data[2]
                timeframe = snap_data[3]
                last_snap = snap_data[4][:10] if snap_data[4] else 'N/A'
            elif back_data:
                name = back_data[1]
                symbol = back_data[2]
                timeframe = back_data[3]
                last_snap = 'N/A'
            else:
                continue

            last_back = back_data[4][:10] if back_data and back_data[4] else 'N/A'

            print(f"{strat_id:<5} | {name[:30]:<30} | {symbol:<10} | {timeframe:<5} | {last_snap:<12} | {last_back:<12}")

    except Exception as e:
        print(f"\nError listing strategies: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Query and display strategy performance history",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Show last 30 days of snapshots for strategy 1
  python execution/show_strategy_performance.py --strategy-id 1

  # Show last 90 days of backtest results
  python execution/show_strategy_performance.py --strategy-id 1 --days 90 --data-type backtests

  # Compare live vs backtest performance
  python execution/show_strategy_performance.py --strategy-id 1 --compare

  # Check for performance degradation
  python execution/show_strategy_performance.py --strategy-id 1 --degradation

  # List all strategies in database
  python execution/show_strategy_performance.py --list-all
        """
    )

    parser.add_argument('--strategy-id', type=int, help='Strategy ID to query')
    parser.add_argument('--days', type=int, default=30, help='Number of days to look back (default: 30)')
    parser.add_argument('--data-type', choices=['snapshots', 'backtests'], default='snapshots',
                        help='Type of data to display (default: snapshots)')
    parser.add_argument('--compare', action='store_true',
                        help='Show live vs backtest comparison')
    parser.add_argument('--degradation', action='store_true',
                        help='Show performance degradation analysis')
    parser.add_argument('--lookback', type=int, default=90,
                        help='Lookback period for degradation analysis (default: 90 days)')
    parser.add_argument('--window', type=int, default=30,
                        help='Rolling window for degradation analysis (default: 30 days)')
    parser.add_argument('--list-all', action='store_true',
                        help='List all strategies in database')
    parser.add_argument('--db-path', type=str, default='database/performance.sqlite',
                        help='Path to performance database (default: database/performance.sqlite)')

    args = parser.parse_args()

    # Validate arguments
    if not args.list_all and args.strategy_id is None:
        parser.error("--strategy-id is required unless using --list-all")

    # Connect to database
    try:
        db = StrategyPerformanceDB(args.db_path)
        db.connect()
    except Exception as e:
        print(f"Error connecting to database: {e}")
        sys.exit(1)

    try:
        if args.list_all:
            # List all strategies
            list_all_strategies(db)

        elif args.compare:
            # Show comparison
            show_comparison(db, args.strategy_id)

        elif args.degradation:
            # Show degradation analysis
            show_degradation(db, args.strategy_id, args.lookback, args.window)

        else:
            # Show historical performance
            show_historical_performance(db, args.strategy_id, args.days, args.data_type)

        print("\n" + "="*70 + "\n")

    finally:
        db.disconnect()


if __name__ == "__main__":
    main()
