# Version: 1.0.0
"""
Filter and export winning strategies to portfolio format.
Filters strategies with Profit Factor >= threshold from backtest results.
"""
import json
import argparse
from pathlib import Path
from datetime import datetime

def filter_strategies(results_file: Path, candidates_file: Path, min_pf: float = 1.5, min_trades: int = 5):
    """Filter strategies by profit factor threshold."""
    
    with open(results_file) as f:
        results = json.load(f)
    
    with open(candidates_file) as f:
        candidates = json.load(f)
    
    # Create lookup for candidates by symbol
    candidate_lookup = {c['symbol']: c for c in candidates['strategies']}
    
    # Filter winning strategies
    winners = []
    for r in results['results']:
        if r['profit_factor'] >= min_pf and r['trades'] >= min_trades:
            symbol = r['symbol']
            if symbol in candidate_lookup:
                strategy = candidate_lookup[symbol].copy()
                strategy['backtest_metrics'] = {
                    'total_pips': r['total_pips'],
                    'win_rate': r['win_rate'],
                    'profit_factor': r['profit_factor'],
                    'trades': r['trades'],
                    'max_drawdown_pct': r.get('max_drawdown_pct', 0)
                }
                winners.append(strategy)
    
    # Sort by profit factor descending
    winners.sort(key=lambda x: x['backtest_metrics']['profit_factor'], reverse=True)
    return winners


def main():
    parser = argparse.ArgumentParser(description='Filter winning strategies for portfolio')
    parser.add_argument('--min-pf', type=float, default=1.5, help='Minimum profit factor')
    parser.add_argument('--min-trades', type=int, default=5, help='Minimum number of trades')
    parser.add_argument('--output', type=str, default='portfolio_candidates.json', help='Output filename')
    args = parser.parse_args()
    
    base_path = Path(__file__).parent.parent
    reports_dir = base_path / 'StrategyFactory' / 'reports'
    candidates_dir = base_path / 'StrategyFactory' / 'candidates'
    output_dir = base_path / 'StrategyFactory' / 'portfolios'
    output_dir.mkdir(exist_ok=True)
    
    all_winners = []
    
    for timeframe in ['H1', 'H4', 'D1']:
        results_file = reports_dir / f'backtest_results_{timeframe}.json'
        candidates_file = candidates_dir / f'discovery_candidates_{timeframe}.json'
        
        if results_file.exists() and candidates_file.exists():
            winners = filter_strategies(results_file, candidates_file, args.min_pf, args.min_trades)
            all_winners.extend(winners)
            print(f"{timeframe}: {len(winners)} strategies with PF >= {args.min_pf}")
    
    # Create portfolio output
    portfolio = {
        'created_at': datetime.now().isoformat(),
        'filter_criteria': {
            'min_profit_factor': args.min_pf,
            'min_trades': args.min_trades
        },
        'total_strategies': len(all_winners),
        'strategies': all_winners
    }
    
    output_file = output_dir / args.output
    with open(output_file, 'w') as f:
        json.dump(portfolio, f, indent=2)
    
    print(f"\n{'='*60}")
    print(f"Portfolio saved: {output_file}")
    print(f"Total strategies: {len(all_winners)}")
    print(f"\nTop 5 by Profit Factor:")
    for s in all_winners[:5]:
        m = s['backtest_metrics']
        print(f"  {s['symbol']} ({s['timeframe']}): PF={m['profit_factor']:.2f}, WR={m['win_rate']*100:.0f}%, Pips={m['total_pips']:.0f}")


if __name__ == '__main__':
    main()
