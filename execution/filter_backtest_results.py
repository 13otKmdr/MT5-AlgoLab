"""
Filter Portfolio Based on Backtest Results
Remove poor performing strategies and create optimized portfolio.
"""
import json
import argparse
from pathlib import Path
from datetime import datetime


def filter_portfolio(results_file: str, portfolio_file: str, output_file: str,
                     min_trades: int = 10,
                     min_win_rate: float = 0.45,
                     min_sharpe: float = -3.0,
                     max_loss: float = -50.0):
    """
    Filter portfolio based on backtest results.

    Args:
        results_file: Path to backtest results JSON
        portfolio_file: Path to original portfolio JSON
        output_file: Path to filtered portfolio output
        min_trades: Minimum number of trades required
        min_win_rate: Minimum win rate (0-1)
        min_sharpe: Minimum Sharpe ratio
        max_loss: Maximum acceptable loss (negative value)
    """
    # Load backtest results
    with open(results_file, 'r') as f:
        results_data = json.load(f)

    # Load original portfolio
    with open(portfolio_file, 'r') as f:
        portfolio = json.load(f)

    strategies = results_data.get('strategies', [])
    original_strategies = {s['symbol']: s for s in portfolio.get('strategies', [])}

    print(f"Analyzing {len(strategies)} strategies...")
    print(f"\nFilter Criteria:")
    print(f"  - Min trades: {min_trades}")
    print(f"  - Min win rate: {min_win_rate:.0%}")
    print(f"  - Min Sharpe: {min_sharpe}")
    print(f"  - Max loss: ${max_loss}")
    print()

    kept = []
    removed = []

    for result in strategies:
        symbol = result['symbol']
        metrics = result['metrics']

        trades = metrics['total_trades']
        win_rate = metrics['win_rate']
        profit = metrics['total_profit']
        sharpe = metrics['sharpe_ratio']

        # Apply filters
        reasons = []

        if trades < min_trades:
            reasons.append(f"trades={trades} < {min_trades}")
        if win_rate < min_win_rate:
            reasons.append(f"WR={win_rate:.1%} < {min_win_rate:.0%}")
        if sharpe < min_sharpe:
            reasons.append(f"Sharpe={sharpe:.2f} < {min_sharpe}")
        if profit < max_loss:
            reasons.append(f"Loss=${profit:.2f} > ${max_loss}")

        if reasons:
            removed.append({
                'symbol': symbol,
                'trades': trades,
                'win_rate': win_rate,
                'profit': profit,
                'sharpe': sharpe,
                'reasons': reasons
            })
        else:
            kept.append({
                'symbol': symbol,
                'trades': trades,
                'win_rate': win_rate,
                'profit': profit,
                'sharpe': sharpe,
                'strategy': original_strategies.get(symbol)
            })

    # Print removed strategies
    print(f"REMOVED ({len(removed)} strategies):")
    print("-" * 60)
    for r in removed:
        print(f"  {r['symbol']}: {', '.join(r['reasons'])}")

    # Print kept strategies
    print(f"\nKEPT ({len(kept)} strategies):")
    print("-" * 60)
    for k in sorted(kept, key=lambda x: x['profit'], reverse=True):
        print(f"  {k['symbol']}: {k['trades']} trades, {k['win_rate']:.1%} WR, ${k['profit']:.2f}, Sharpe {k['sharpe']:.2f}")

    # Build filtered portfolio
    filtered_portfolio = {
        "description": portfolio.get('description', '') + " (Filtered)",
        "timeframe": portfolio.get('timeframe', 'H1'),
        "generated": datetime.now().isoformat(),
        "filter_criteria": {
            "min_trades": min_trades,
            "min_win_rate": min_win_rate,
            "min_sharpe": min_sharpe,
            "max_loss": max_loss
        },
        "original_count": len(strategies),
        "filtered_count": len(kept),
        "strategies": [k['strategy'] for k in kept if k['strategy']]
    }

    # Save filtered portfolio
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(filtered_portfolio, f, indent=2)

    print(f"\nFiltered portfolio saved to: {output_file}")
    print(f"  Original: {len(strategies)} strategies")
    print(f"  Filtered: {len(kept)} strategies")

    # Calculate expected performance
    if kept:
        total_profit = sum(k['profit'] for k in kept)
        avg_win_rate = sum(k['win_rate'] for k in kept) / len(kept)
        avg_sharpe = sum(k['sharpe'] for k in kept) / len(kept)
        print(f"\nExpected Performance (filtered):")
        print(f"  Total Profit: ${total_profit:.2f}")
        print(f"  Avg Win Rate: {avg_win_rate:.1%}")
        print(f"  Avg Sharpe: {avg_sharpe:.2f}")

    return filtered_portfolio


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Filter Portfolio Based on Backtest Results")
    parser.add_argument('--results', '-r', required=True, help='Backtest results JSON file')
    parser.add_argument('--portfolio', '-p', required=True, help='Original portfolio JSON file')
    parser.add_argument('--output', '-o', required=True, help='Filtered portfolio output file')
    parser.add_argument('--min-trades', type=int, default=10, help='Minimum trades required')
    parser.add_argument('--min-wr', type=float, default=0.45, help='Minimum win rate (0-1)')
    parser.add_argument('--min-sharpe', type=float, default=-3.0, help='Minimum Sharpe ratio')
    parser.add_argument('--max-loss', type=float, default=-50.0, help='Maximum acceptable loss')

    args = parser.parse_args()

    filter_portfolio(
        args.results,
        args.portfolio,
        args.output,
        args.min_trades,
        args.min_wr,
        args.min_sharpe,
        args.max_loss
    )
