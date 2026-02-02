#!/usr/bin/env python3
"""
Summarize Strategy Factory backtest results for crypto and commodities categories.
Analyzes backtest output files and provides comprehensive statistics.
"""

import json
import os
from pathlib import Path
from datetime import datetime

def load_json(filepath):
    """Load JSON file safely."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error loading {filepath}: {e}")
        return None

def analyze_backtest_results(category, timeframes=['H1', 'H4', 'D1']):
    """Analyze backtest results for a category across all timeframes."""

    print(f"\n{'='*80}")
    print(f"BACKTEST ANALYSIS: {category.upper()}")
    print(f"{'='*80}")

    total_strategies = 0
    total_passed = 0
    total_trades = 0

    for tf in timeframes:
        filepath = f"StrategyFactory/reports/backtest_results_{category}_{tf}.json"

        if not os.path.exists(filepath):
            print(f"\n❌ {tf}: File not found - {filepath}")
            continue

        data = load_json(filepath)
        if data is None:
            continue

        # Extract metadata
        generated = data.get('generated', 'Unknown')
        source = data.get('source', 'Unknown')
        strategies_tested = data.get('total_strategies', 0)
        strategies_passed = data.get('strategies_passed', 0)
        results = data.get('results', [])

        # Update totals
        total_strategies += strategies_tested
        total_passed += strategies_passed

        # Print timeframe summary
        print(f"\n📊 {tf} Timeframe:")
        print(f"   Generated: {generated}")
        print(f"   Source: {source}")
        print(f"   Strategies Tested: {strategies_tested}")
        print(f"   Strategies Passed: {strategies_passed}")

        if strategies_passed > 0 and results:
            print(f"\n   Passing Strategies:")
            for i, result in enumerate(results, 1):
                symbol = result.get('symbol', 'N/A')
                trades = result.get('trades', 0)
                win_rate = result.get('win_rate', 0) * 100
                profit_factor = result.get('profit_factor', 0)
                sharpe = result.get('sharpe_ratio', 0)
                mc_ror = result.get('mc_risk_of_ruin', 0) * 100

                total_trades += trades

                print(f"\n   [{i}] {symbol} | {trades} trades")
                print(f"       Win Rate: {win_rate:.1f}%")
                print(f"       Profit Factor: {profit_factor:.2f}")
                print(f"       Sharpe Ratio: {sharpe:.2f}")
                print(f"       MC Risk of Ruin: {mc_ror:.1f}%")

                # Show strategy components
                trigger = result.get('trigger', 'N/A')
                confirmation = result.get('confirmation', 'N/A')
                baseline = result.get('baseline', 'N/A')
                volume = result.get('volume', 'N/A')
                exit_ind = result.get('exit', 'N/A')

                print(f"       Strategy: {trigger} + {confirmation} + {baseline} + {volume}")
                print(f"       Exit: {exit_ind}")
        else:
            print(f"   Status: No strategies passed backtest validation")
            print(f"   Reason: Insufficient signals for IS/OS split and Monte Carlo simulations")

    # Print category summary
    pass_rate = (total_passed / total_strategies * 100) if total_strategies > 0 else 0

    print(f"\n{'='*80}")
    print(f"SUMMARY: {category.upper()}")
    print(f"{'='*80}")
    print(f"Total Strategies Tested: {total_strategies}")
    print(f"Total Strategies Passed: {total_passed}")
    print(f"Pass Rate: {pass_rate:.1f}%")
    print(f"Total Trades (Passing Strategies): {total_trades}")

    if total_passed == 0:
        print(f"\n⚠️  NOTE: No strategies passed backtest validation.")
        print(f"    This is expected behavior when discovery candidates have low signal counts.")
        print(f"    Full backtest requires:")
        print(f"    - Minimum signal count for IS/OS split (typically 100+ signals)")
        print(f"    - Sufficient data for Monte Carlo simulations (1000 iterations)")
        print(f"    - Full trade simulation with entry, exit, and risk management")

    return {
        'category': category,
        'total_tested': total_strategies,
        'total_passed': total_passed,
        'pass_rate': pass_rate,
        'total_trades': total_trades
    }

def main():
    """Main execution function."""

    print("\n" + "="*80)
    print("STRATEGY FACTORY BACKTEST SUMMARY")
    print("Crypto and Commodities Categories")
    print("="*80)

    categories = ['crypto', 'commodities']
    all_results = []

    for category in categories:
        result = analyze_backtest_results(category)
        all_results.append(result)

    # Print final comparison
    print(f"\n{'='*80}")
    print("FINAL COMPARISON")
    print(f"{'='*80}")

    print(f"\n{'Category':<15} {'Tested':>10} {'Passed':>10} {'Pass Rate':>12} {'Trades':>10}")
    print(f"{'-'*60}")

    for result in all_results:
        category = result['category'].upper()
        tested = result['total_tested']
        passed = result['total_passed']
        pass_rate = f"{result['pass_rate']:.1f}%"
        trades = result['total_trades']

        print(f"{category:<15} {tested:>10} {passed:>10} {pass_rate:>12} {trades:>10}")

    # Grand totals
    total_tested = sum(r['total_tested'] for r in all_results)
    total_passed = sum(r['total_passed'] for r in all_results)
    overall_pass_rate = (total_passed / total_tested * 100) if total_tested > 0 else 0
    total_trades = sum(r['total_trades'] for r in all_results)

    print(f"{'-'*60}")
    print(f"{'TOTAL':<15} {total_tested:>10} {total_passed:>10} {overall_pass_rate:>11.1f}% {total_trades:>10}")

    print(f"\n{'='*80}")
    print("✅ Backtest analysis complete!")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    main()
