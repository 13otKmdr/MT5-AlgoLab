#!/usr/bin/env python3
"""
Generate comprehensive summary report for FTMO Discovery and Strategy Factory.

This script aggregates discovery and backtest results across all 7 categories
and 3 timeframes, providing statistics on:
- Candidates found per category/timeframe
- Pass rates per category/timeframe
- Robustness scores (if available)

Usage:
    python execution/generate_summary_report.py

Output:
    - Console summary report
    - JSON file: .tmp/ftmo_discovery_summary.json
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


# Define all expected files (7 categories × 3 timeframes = 21 files each)
CATEGORIES = [
    'crypto',
    'commodities',
    'indices',
    'spot_fx_tier1',
    'spot_fx_tier2',
    'spot_fx_tier3',
    'spot_fx_tier4'
]

TIMEFRAMES = ['H1', 'H4', 'D1']

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'DiscoveryEngine'))


def load_discovery_file(category: str, timeframe: str) -> Dict[str, Any]:
    """
    Load and parse a discovery result file.

    Returns:
        Dict with candidates, signals, and symbols counts
    """
    filepath = PROJECT_ROOT / 'DiscoveryEngine' / 'database' / f"volume_analysis_{category}_{timeframe}.json"

    result = {
        'category': category,
        'timeframe': timeframe,
        'exists': False,
        'candidates': 0,
        'signals': 0,
        'symbols': 0,
        'valid': False
    }

    if not filepath.exists():
        return result

    result['exists'] = True

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        result['valid'] = True

        # Extract candidates and signals
        if isinstance(data, list):
            result['candidates'] = len(data)

            # Count signals and unique symbols
            seen_symbols = set()
            total_signals = 0

            for candidate in data:
                if isinstance(candidate, dict):
                    # Count signals
                    if 'combined_signal_count' in candidate:
                        try:
                            total_signals += int(candidate['combined_signal_count'])
                        except (ValueError, TypeError):
                            pass

                    # Track symbols
                    if 'symbol' in candidate:
                        seen_symbols.add(candidate['symbol'])

            result['signals'] = total_signals
            result['symbols'] = len(seen_symbols)

        elif isinstance(data, dict) and 'results' in data:
            results_list = data['results']
            result['candidates'] = len(results_list)

            # Count signals and unique symbols
            seen_symbols = set()
            total_signals = 0

            for candidate in results_list:
                if isinstance(candidate, dict):
                    # Count signals
                    if 'combined_signal_count' in candidate:
                        try:
                            total_signals += int(candidate['combined_signal_count'])
                        except (ValueError, TypeError):
                            pass

                    # Track symbols
                    if 'symbol' in candidate:
                        seen_symbols.add(candidate['symbol'])

            result['signals'] = total_signals
            result['symbols'] = len(seen_symbols)

    except Exception as e:
        result['error'] = str(e)

    return result


def load_backtest_file(category: str, timeframe: str) -> Dict[str, Any]:
    """
    Load and parse a backtest result file.

    Returns:
        Dict with strategies tested, passed, trades, and robustness scores
    """
    filepath = PROJECT_ROOT / 'StrategyFactory' / 'reports' / f"backtest_results_{category}_{timeframe}.json"

    result = {
        'category': category,
        'timeframe': timeframe,
        'exists': False,
        'strategies_tested': 0,
        'strategies_passed': 0,
        'trades': 0,
        'pass_rate': 0.0,
        'robustness_scores': [],
        'valid': False
    }

    if not filepath.exists():
        return result

    result['exists'] = True

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        result['valid'] = True

        # Extract summary fields if available at top level
        if 'total_strategies' in data:
            result['strategies_tested'] = int(data.get('total_strategies', 0))

        if 'strategies_passed' in data:
            result['strategies_passed'] = int(data.get('strategies_passed', 0))

        # Most common structure - dict with 'results' key
        if 'results' in data and isinstance(data['results'], list):
            results_list = data['results']

            if result['strategies_tested'] == 0:
                result['strategies_tested'] = len(results_list)

            # Count passed strategies, trades, and extract robustness scores
            total_trades = 0
            robustness_scores = []

            for strategy in results_list:
                if isinstance(strategy, dict):
                    # Check if strategy passed
                    if strategy.get('passed', False) or strategy.get('is_valid', False):
                        if 'strategies_passed' not in data:
                            result['strategies_passed'] += 1

                    # Count trades
                    trades = strategy.get('trades') or strategy.get('total_trades') or strategy.get('trade_count')
                    if trades is not None:
                        try:
                            total_trades += int(trades)
                        except (ValueError, TypeError):
                            pass

                    # Extract robustness score if available
                    if 'robustness_score' in strategy:
                        try:
                            robustness_scores.append(float(strategy['robustness_score']))
                        except (ValueError, TypeError):
                            pass

            result['trades'] = total_trades
            result['robustness_scores'] = robustness_scores

        # Alternative structures (similar to validate_all_backtest_files.py)
        elif 'candidates' in data and isinstance(data['candidates'], list):
            results_list = data['candidates']
            result['strategies_tested'] = len(results_list)

            passed_count = 0
            total_trades = 0
            robustness_scores = []

            for strategy in results_list:
                if isinstance(strategy, dict):
                    if strategy.get('passed', False) or strategy.get('is_valid', False):
                        passed_count += 1

                    trades = strategy.get('trades') or strategy.get('total_trades') or strategy.get('trade_count')
                    if trades is not None:
                        try:
                            total_trades += int(trades)
                        except (ValueError, TypeError):
                            pass

                    if 'robustness_score' in strategy:
                        try:
                            robustness_scores.append(float(strategy['robustness_score']))
                        except (ValueError, TypeError):
                            pass

            result['strategies_passed'] = passed_count
            result['trades'] = total_trades
            result['robustness_scores'] = robustness_scores

        elif 'passed' in data or 'failed' in data:
            passed_count = 0
            failed_count = 0
            total_trades = 0
            robustness_scores = []

            if 'passed' in data and isinstance(data['passed'], list):
                passed_count = len(data['passed'])
                for strategy in data['passed']:
                    if isinstance(strategy, dict):
                        trades = strategy.get('trades') or strategy.get('total_trades') or strategy.get('trade_count')
                        if trades is not None:
                            try:
                                total_trades += int(trades)
                            except (ValueError, TypeError):
                                pass

                        if 'robustness_score' in strategy:
                            try:
                                robustness_scores.append(float(strategy['robustness_score']))
                            except (ValueError, TypeError):
                                pass

            if 'failed' in data and isinstance(data['failed'], list):
                failed_count = len(data['failed'])

            result['strategies_tested'] = passed_count + failed_count
            result['strategies_passed'] = passed_count
            result['trades'] = total_trades
            result['robustness_scores'] = robustness_scores

        # Calculate pass rate
        if result['strategies_tested'] > 0:
            result['pass_rate'] = 100.0 * result['strategies_passed'] / result['strategies_tested']

    except Exception as e:
        result['error'] = str(e)

    return result


def generate_summary_report() -> Dict[str, Any]:
    """
    Generate comprehensive summary report for all categories and timeframes.

    Returns:
        Dict with complete summary statistics
    """
    print("=" * 80)
    print("FTMO DISCOVERY AND STRATEGY FACTORY - COMPREHENSIVE SUMMARY REPORT")
    print("=" * 80)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    summary = {
        'generated': datetime.now().isoformat(),
        'categories': {},
        'timeframes': {
            'H1': {
                'discovery': {'candidates': 0, 'signals': 0, 'symbols': 0},
                'backtest': {'tested': 0, 'passed': 0, 'trades': 0}
            },
            'H4': {
                'discovery': {'candidates': 0, 'signals': 0, 'symbols': 0},
                'backtest': {'tested': 0, 'passed': 0, 'trades': 0}
            },
            'D1': {
                'discovery': {'candidates': 0, 'signals': 0, 'symbols': 0},
                'backtest': {'tested': 0, 'passed': 0, 'trades': 0}
            }
        },
        'totals': {
            'discovery': {'candidates': 0, 'signals': 0, 'symbols': 0},
            'backtest': {'tested': 0, 'passed': 0, 'trades': 0},
            'pass_rate': 0.0
        },
        'robustness_available': False,
        'robustness_scores': [],
        'files': {
            'discovery': [],
            'backtest': []
        }
    }

    # Process each category
    for category in CATEGORIES:
        print(f"\n{'=' * 80}")
        print(f"{category.upper().replace('_', ' ')}")
        print(f"{'=' * 80}")

        category_data = {
            'timeframes': {},
            'totals': {
                'discovery': {'candidates': 0, 'signals': 0, 'symbols': 0},
                'backtest': {'tested': 0, 'passed': 0, 'trades': 0, 'pass_rate': 0.0}
            }
        }

        for timeframe in TIMEFRAMES:
            # Load discovery data
            discovery_data = load_discovery_file(category, timeframe)
            backtest_data = load_backtest_file(category, timeframe)

            # Store file data
            summary['files']['discovery'].append(discovery_data)
            summary['files']['backtest'].append(backtest_data)

            # Update timeframe totals
            summary['timeframes'][timeframe]['discovery']['candidates'] += discovery_data['candidates']
            summary['timeframes'][timeframe]['discovery']['signals'] += discovery_data['signals']
            summary['timeframes'][timeframe]['discovery']['symbols'] += discovery_data['symbols']

            summary['timeframes'][timeframe]['backtest']['tested'] += backtest_data['strategies_tested']
            summary['timeframes'][timeframe]['backtest']['passed'] += backtest_data['strategies_passed']
            summary['timeframes'][timeframe]['backtest']['trades'] += backtest_data['trades']

            # Update category totals
            category_data['totals']['discovery']['candidates'] += discovery_data['candidates']
            category_data['totals']['discovery']['signals'] += discovery_data['signals']
            category_data['totals']['discovery']['symbols'] += discovery_data['symbols']

            category_data['totals']['backtest']['tested'] += backtest_data['strategies_tested']
            category_data['totals']['backtest']['passed'] += backtest_data['strategies_passed']
            category_data['totals']['backtest']['trades'] += backtest_data['trades']

            # Collect robustness scores
            if backtest_data['robustness_scores']:
                summary['robustness_available'] = True
                summary['robustness_scores'].extend(backtest_data['robustness_scores'])

            # Store timeframe data
            category_data['timeframes'][timeframe] = {
                'discovery': {
                    'candidates': discovery_data['candidates'],
                    'signals': discovery_data['signals'],
                    'symbols': discovery_data['symbols']
                },
                'backtest': {
                    'tested': backtest_data['strategies_tested'],
                    'passed': backtest_data['strategies_passed'],
                    'trades': backtest_data['trades'],
                    'pass_rate': backtest_data['pass_rate'],
                    'robustness_count': len(backtest_data['robustness_scores'])
                }
            }

            # Print timeframe details
            pass_rate_str = f"{backtest_data['pass_rate']:.1f}%" if backtest_data['strategies_tested'] > 0 else "N/A"
            robustness_str = f"{len(backtest_data['robustness_scores'])} scores" if backtest_data['robustness_scores'] else "None"

            print(f"\n  {timeframe} Timeframe:")
            print(f"    Discovery: {discovery_data['candidates']} candidates, {discovery_data['signals']} signals, {discovery_data['symbols']} symbols")
            print(f"    Backtest:  {backtest_data['strategies_tested']} tested, {backtest_data['strategies_passed']} passed ({pass_rate_str}), {backtest_data['trades']} trades")
            print(f"    Robustness: {robustness_str}")

        # Calculate category pass rate
        if category_data['totals']['backtest']['tested'] > 0:
            category_data['totals']['backtest']['pass_rate'] = (
                100.0 * category_data['totals']['backtest']['passed'] /
                category_data['totals']['backtest']['tested']
            )

        # Print category summary
        print(f"\n  Category Totals:")
        print(f"    Discovery: {category_data['totals']['discovery']['candidates']} candidates, "
              f"{category_data['totals']['discovery']['signals']} signals, "
              f"{category_data['totals']['discovery']['symbols']} symbols")
        print(f"    Backtest:  {category_data['totals']['backtest']['tested']} tested, "
              f"{category_data['totals']['backtest']['passed']} passed "
              f"({category_data['totals']['backtest']['pass_rate']:.1f}%), "
              f"{category_data['totals']['backtest']['trades']} trades")

        summary['categories'][category] = category_data

    # Calculate overall totals
    for category_data in summary['categories'].values():
        summary['totals']['discovery']['candidates'] += category_data['totals']['discovery']['candidates']
        summary['totals']['discovery']['signals'] += category_data['totals']['discovery']['signals']
        summary['totals']['discovery']['symbols'] += category_data['totals']['discovery']['symbols']

        summary['totals']['backtest']['tested'] += category_data['totals']['backtest']['tested']
        summary['totals']['backtest']['passed'] += category_data['totals']['backtest']['passed']
        summary['totals']['backtest']['trades'] += category_data['totals']['backtest']['trades']

    # Calculate overall pass rate
    if summary['totals']['backtest']['tested'] > 0:
        summary['totals']['pass_rate'] = (
            100.0 * summary['totals']['backtest']['passed'] /
            summary['totals']['backtest']['tested']
        )

    # Print overall summary
    print(f"\n\n{'=' * 80}")
    print("OVERALL SUMMARY")
    print(f"{'=' * 80}")

    print(f"\nDiscovery Pipeline:")
    print(f"  Total Candidates: {summary['totals']['discovery']['candidates']:,}")
    print(f"  Total Signals: {summary['totals']['discovery']['signals']:,}")
    print(f"  Total Symbols: {summary['totals']['discovery']['symbols']}")

    print(f"\nBacktest Results:")
    print(f"  Total Strategies Tested: {summary['totals']['backtest']['tested']}")
    print(f"  Total Strategies Passed: {summary['totals']['backtest']['passed']}")
    print(f"  Overall Pass Rate: {summary['totals']['pass_rate']:.1f}%")
    print(f"  Total Trades (Passing Strategies): {summary['totals']['backtest']['trades']}")

    print(f"\nRobustness Scores:")
    if summary['robustness_available']:
        scores = summary['robustness_scores']
        print(f"  Available: YES")
        print(f"  Total Scores: {len(scores)}")
        if scores:
            print(f"  Average: {sum(scores)/len(scores):.1f}")
            print(f"  Min: {min(scores):.1f}")
            print(f"  Max: {max(scores):.1f}")
    else:
        print(f"  Available: NO")
        print(f"  Note: Robustness scores not found in backtest results.")
        print(f"  This may be due to:")
        print(f"    - Backtest files generated with older version of run_batch_backtest.py")
        print(f"    - Missing enhanced Monte Carlo simulation fields")

    # Print timeframe comparison
    print(f"\n\n{'=' * 80}")
    print("TIMEFRAME COMPARISON")
    print(f"{'=' * 80}")

    print(f"\n{'Timeframe':<10} {'Candidates':>12} {'Signals':>12} {'Tested':>8} {'Passed':>8} {'Pass Rate':>10}")
    print(f"{'-' * 70}")

    for tf in TIMEFRAMES:
        discovery = summary['timeframes'][tf]['discovery']
        backtest = summary['timeframes'][tf]['backtest']
        pass_rate = 0.0
        if backtest['tested'] > 0:
            pass_rate = 100.0 * backtest['passed'] / backtest['tested']

        print(f"{tf:<10} {discovery['candidates']:>12,} {discovery['signals']:>12,} "
              f"{backtest['tested']:>8} {backtest['passed']:>8} {pass_rate:>9.1f}%")

    print(f"\n{'=' * 80}")
    print("✅ Summary report generation complete!")
    print(f"{'=' * 80}\n")

    return summary


def main():
    """Main entry point."""
    # Generate summary report
    summary = generate_summary_report()

    # Save results to file
    output_file = PROJECT_ROOT / '.tmp' / 'ftmo_discovery_summary.json'
    output_file.parent.mkdir(exist_ok=True)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"Summary report saved to: {output_file}\n")

    return 0


if __name__ == '__main__':
    sys.exit(main())
