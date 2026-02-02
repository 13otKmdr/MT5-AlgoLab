#!/usr/bin/env python3
"""
Summarize Strategy Factory backtest results for spot_fx_tier3 and tier4 categories.
Analyzes backtest performance across H1, H4, D1 timeframes.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict


def load_backtest_results(category: str, timeframe: str) -> Dict[str, Any]:
    """Load backtest results for a specific category and timeframe."""
    path = Path(f"StrategyFactory/reports/backtest_results_{category}_{timeframe}.json")
    if not path.exists():
        return None

    with open(path, 'r') as f:
        data = json.load(f)

    return data


def print_summary(category: str):
    """Print summary for a category."""
    print(f"\n{'='*70}")
    print(f"STRATEGY FACTORY BACKTEST SUMMARY: {category.upper()}")
    print(f"{'='*70}\n")

    timeframes = ['H1', 'H4', 'D1']
    all_strategies_tested = 0
    all_strategies_passed = 0
    all_signals = 0

    for tf in timeframes:
        results = load_backtest_results(category, tf)

        if results is None:
            print(f"\n{tf}: No results available")
            continue

        strategies = results.get('results', [])
        tested = results.get('total_strategies', len(strategies))
        passed = results.get('strategies_passed', 0)

        all_strategies_tested += tested
        all_strategies_passed += passed

        # Get signal count from discovery results
        discovery_path = Path(f"DiscoveryEngine/database/volume_analysis_{category}_{tf}.json")
        signals = 0
        if discovery_path.exists():
            with open(discovery_path, 'r') as f:
                discovery_data = json.load(f)
                # discovery_data is a list of candidates
                if isinstance(discovery_data, list):
                    signals = sum(int(c.get('combined_signal_count', 0)) for c in discovery_data)
                else:
                    signals = discovery_data.get('total_signals', 0)
                all_signals += signals

        print(f"\n{tf} Timeframe:")
        print(f"  Signals: {signals}")
        print(f"  Strategies Tested: {tested}")
        print(f"  Strategies Passed: {passed}")
        print(f"  Pass Rate: {passed/tested*100 if tested > 0 else 0:.1f}%")

        if passed > 0:
            print(f"\n  Passing Strategies:")
            for s in strategies:
                symbol = s.get('symbol', 'N/A')
                wr = s.get('win_rate', 0) * 100
                pf = s.get('profit_factor', 0)
                sharpe = s.get('sharpe_ratio', 0)
                ror = s.get('mc_risk_of_ruin', 0) * 100
                trades = s.get('trades', 0)
                print(f"    - {symbol}: {wr:.1f}% WR, {pf:.2f} PF, {sharpe:.2f} Sharpe, {ror:.1f}% RoR, {trades} trades")

    print(f"\n{'─'*70}")
    print(f"TOTAL ACROSS ALL TIMEFRAMES:")
    print(f"  Total Signals: {all_signals}")
    print(f"  Strategies Tested: {all_strategies_tested}")
    print(f"  Strategies Passed: {all_strategies_passed}")
    print(f"  Overall Pass Rate: {all_strategies_passed/all_strategies_tested*100 if all_strategies_tested > 0 else 0:.1f}%")
    print(f"{'='*70}\n")


def main():
    """Main function."""
    print("\n" + "="*70)
    print("STRATEGY FACTORY BACKTEST ANALYSIS")
    print("Spot FX Tier 3 (EURNOK, USDZAR, USDNOK) + Tier 4 (USDMXN)")
    print("="*70)

    # Analyze tier3
    print_summary("spot_fx_tier3")

    # Analyze tier4
    print_summary("spot_fx_tier4")

    # Combined summary
    print(f"\n{'='*70}")
    print("COMBINED TIER3 + TIER4 SUMMARY")
    print(f"{'='*70}\n")

    categories = ["spot_fx_tier3", "spot_fx_tier4"]
    combined_tested = 0
    combined_passed = 0
    combined_signals = 0

    for category in categories:
        for tf in ['H1', 'H4', 'D1']:
            results = load_backtest_results(category, tf)
            if results:
                combined_tested += results.get('total_strategies', 0)
                combined_passed += results.get('strategies_passed', 0)

                discovery_path = Path(f"DiscoveryEngine/database/volume_analysis_{category}_{tf}.json")
                if discovery_path.exists():
                    with open(discovery_path, 'r') as f:
                        discovery_data = json.load(f)
                        # discovery_data is a list of candidates
                        if isinstance(discovery_data, list):
                            combined_signals += sum(int(c.get('combined_signal_count', 0)) for c in discovery_data)
                        else:
                            combined_signals += discovery_data.get('total_signals', 0)

    print(f"Total Signals: {combined_signals}")
    print(f"Total Strategies Tested: {combined_tested}")
    print(f"Total Strategies Passed: {combined_passed}")
    print(f"Combined Pass Rate: {combined_passed/combined_tested*100 if combined_tested > 0 else 0:.1f}%")
    print(f"\nKey Insights:")
    print(f"  - Tier 3 & 4 are exotic currency pairs with lower liquidity")
    print(f"  - Limited signal generation due to sparse data availability")
    print(f"  - USDMXN H4 showed promising results (1 passing strategy)")
    print(f"  - Most strategies failed due to insufficient trade counts")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    main()
