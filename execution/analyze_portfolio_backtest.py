#!/usr/bin/env python3
"""
Analyze MT5-PortfolioStrategy Backtest Results
Generates comprehensive performance summary from discovery engine output
"""

import json
from pathlib import Path
from typing import Dict, List
from collections import defaultdict

def load_portfolio_results(filepath: str) -> Dict:
    """Load portfolio backtest results from JSON file"""
    with open(filepath, 'r') as f:
        return json.load(f)

def analyze_portfolio_performance(data: Dict) -> Dict:
    """Analyze portfolio-level performance metrics"""

    strategies = data.get('strategies', [])

    # Overall portfolio metrics
    total_trades = sum(s['metrics']['total_trades'] for s in strategies)
    total_pips = sum(s['metrics']['total_pips'] for s in strategies)
    avg_win_rate = sum(s['metrics']['win_rate'] for s in strategies) / len(strategies)
    avg_edge_score = sum(s['metrics']['edge_score'] for s in strategies) / len(strategies)
    avg_profit_factor = sum(s['metrics']['profit_factor'] for s in strategies) / len(strategies)

    # Profitable vs unprofitable strategies
    profitable = [s for s in strategies if s['metrics']['edge_score'] > 1.0]
    unprofitable = [s for s in strategies if s['metrics']['edge_score'] <= 1.0]

    # Currency exposure analysis
    currency_exposure = defaultdict(lambda: {'count': 0, 'total_pips': 0, 'avg_edge': 0})

    for strategy in strategies:
        base = strategy['base_currency']
        quote = strategy['quote_currency']

        for curr in [base, quote]:
            currency_exposure[curr]['count'] += 1
            currency_exposure[curr]['total_pips'] += strategy['metrics']['total_pips']
            currency_exposure[curr]['avg_edge'] += strategy['metrics']['edge_score']

    # Calculate averages
    for curr, data in currency_exposure.items():
        data['avg_edge'] = data['avg_edge'] / data['count']

    # Top performers
    top_performers = sorted(strategies, key=lambda x: x['metrics']['edge_score'], reverse=True)[:5]

    # Bottom performers
    bottom_performers = sorted(strategies, key=lambda x: x['metrics']['edge_score'])[:5]

    return {
        'portfolio_summary': {
            'total_pairs': len(strategies),
            'profitable_pairs': len(profitable),
            'unprofitable_pairs': len(unprofitable),
            'total_trades': total_trades,
            'total_pips': round(total_pips, 2),
            'avg_win_rate': round(avg_win_rate * 100, 2),
            'avg_edge_score': round(avg_edge_score, 3),
            'avg_profit_factor': round(avg_profit_factor, 3),
            'risk_limit_per_currency': data.get('risk_limit_per_currency', 0.02)
        },
        'profitable_strategies': profitable,
        'unprofitable_strategies': unprofitable,
        'currency_exposure': dict(currency_exposure),
        'top_performers': top_performers,
        'bottom_performers': bottom_performers,
        'metadata': {
            'name': data.get('name'),
            'timestamp': data.get('timestamp'),
            'discovery_method': data.get('discovery_method')
        }
    }

def format_strategy_summary(strategy: Dict) -> str:
    """Format individual strategy summary"""
    m = strategy['metrics']
    return (
        f"{strategy['symbol']:8s} | "
        f"WR: {m['win_rate']*100:5.1f}% | "
        f"Edge: {m['edge_score']:5.2f} | "
        f"PF: {m['profit_factor']:5.2f} | "
        f"Trades: {m['total_trades']:4d} | "
        f"Pips: {m['total_pips']:10.1f} | "
        f"{strategy['trigger']['name']}/{strategy['confirmation']['name']}"
    )

def print_analysis(analysis: Dict):
    """Print formatted analysis to console"""

    meta = analysis['metadata']
    summary = analysis['portfolio_summary']

    print("=" * 100)
    print(f"MT5-PORTFOLIOSTRATEGY BACKTEST RESULTS")
    print("=" * 100)
    print(f"\nName: {meta['name']}")
    print(f"Timestamp: {meta['timestamp']}")
    print(f"Method: {meta['discovery_method']}")

    print("\n" + "=" * 100)
    print("PORTFOLIO SUMMARY")
    print("=" * 100)
    print(f"Total Pairs: {summary['total_pairs']}")
    print(f"Profitable Pairs (Edge > 1.0): {summary['profitable_pairs']} ({summary['profitable_pairs']/summary['total_pairs']*100:.1f}%)")
    print(f"Unprofitable Pairs: {summary['unprofitable_pairs']} ({summary['unprofitable_pairs']/summary['total_pairs']*100:.1f}%)")
    print(f"\nTotal Trades: {summary['total_trades']:,}")
    print(f"Total Pips: {summary['total_pips']:,.2f}")
    print(f"Average Win Rate: {summary['avg_win_rate']:.2f}%")
    print(f"Average Edge Score: {summary['avg_edge_score']:.3f}")
    print(f"Average Profit Factor: {summary['avg_profit_factor']:.3f}")
    print(f"Risk Limit per Currency: {summary['risk_limit_per_currency']*100:.1f}%")

    print("\n" + "=" * 100)
    print("TOP 5 PERFORMERS (by Edge Score)")
    print("=" * 100)
    for strategy in analysis['top_performers']:
        print(format_strategy_summary(strategy))

    print("\n" + "=" * 100)
    print("BOTTOM 5 PERFORMERS (by Edge Score)")
    print("=" * 100)
    for strategy in analysis['bottom_performers']:
        print(format_strategy_summary(strategy))

    print("\n" + "=" * 100)
    print("PROFITABLE STRATEGIES (Edge > 1.0)")
    print("=" * 100)
    for strategy in sorted(analysis['profitable_strategies'], key=lambda x: x['metrics']['edge_score'], reverse=True):
        print(format_strategy_summary(strategy))

    print("\n" + "=" * 100)
    print("CURRENCY EXPOSURE ANALYSIS")
    print("=" * 100)
    print(f"{'Currency':8s} | {'Pairs':>5s} | {'Total Pips':>12s} | {'Avg Edge':>8s}")
    print("-" * 50)
    for curr, data in sorted(analysis['currency_exposure'].items(), key=lambda x: x[1]['total_pips'], reverse=True):
        print(f"{curr:8s} | {data['count']:5d} | {data['total_pips']:12,.1f} | {data['avg_edge']:8.3f}")

    print("\n" + "=" * 100)

def save_analysis(analysis: Dict, output_path: str):
    """Save analysis to JSON file"""
    with open(output_path, 'w') as f:
        json.dump(analysis, f, indent=2)
    print(f"\nAnalysis saved to: {output_path}")

def main():
    # Load portfolio backtest results
    portfolio_file = "/home/user/MT5-AlgoLab/output/discovery_portfolio_20260117_105553.json"

    print(f"Loading portfolio results from: {portfolio_file}")
    data = load_portfolio_results(portfolio_file)

    # Analyze performance
    analysis = analyze_portfolio_performance(data)

    # Print results
    print_analysis(analysis)

    # Save analysis
    output_file = "/home/user/MT5-AlgoLab/output/portfolio_backtest_analysis.json"
    save_analysis(analysis, output_file)

    # Generate markdown report
    report_file = "/home/user/MT5-AlgoLab/output/portfolio_backtest_summary.md"
    with open(report_file, 'w') as f:
        f.write("# MT5-PortfolioStrategy Backtest Results\n\n")
        f.write(f"**Generated**: {analysis['metadata']['timestamp']}\n\n")

        summary = analysis['portfolio_summary']
        f.write("## Portfolio Summary\n\n")
        f.write(f"- **Total Pairs**: {summary['total_pairs']}\n")
        f.write(f"- **Profitable Pairs** (Edge > 1.0): {summary['profitable_pairs']} ({summary['profitable_pairs']/summary['total_pairs']*100:.1f}%)\n")
        f.write(f"- **Total Trades**: {summary['total_trades']:,}\n")
        f.write(f"- **Total Pips**: {summary['total_pips']:,.2f}\n")
        f.write(f"- **Average Win Rate**: {summary['avg_win_rate']:.2f}%\n")
        f.write(f"- **Average Edge Score**: {summary['avg_edge_score']:.3f}\n")
        f.write(f"- **Average Profit Factor**: {summary['avg_profit_factor']:.3f}\n\n")

        f.write("## Top Performers\n\n")
        f.write("| Symbol | Win Rate | Edge Score | Profit Factor | Trades | Total Pips | Strategy |\n")
        f.write("|--------|----------|------------|---------------|--------|------------|----------|\n")
        for s in analysis['top_performers']:
            m = s['metrics']
            f.write(f"| {s['symbol']} | {m['win_rate']*100:.1f}% | {m['edge_score']:.2f} | {m['profit_factor']:.2f} | {m['total_trades']} | {m['total_pips']:.1f} | {s['trigger']['name']}/{s['confirmation']['name']} |\n")

    print(f"Markdown report saved to: {report_file}")

if __name__ == "__main__":
    main()
