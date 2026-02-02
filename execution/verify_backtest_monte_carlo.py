#!/usr/bin/env python3
"""
Verify all backtest results include Monte Carlo simulations and robustness scores.

This script checks all backtest result files for the presence of required Monte Carlo
and robustness fields as specified in the success criteria for subtask 5.5.
"""
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from collections import defaultdict


# Required Monte Carlo and robustness fields
REQUIRED_MONTE_CARLO_FIELDS = [
    'mc_risk_of_ruin',           # Basic Monte Carlo risk of ruin
    'mc_max_dd_95',              # Max drawdown at 95% confidence
]

REQUIRED_ROBUSTNESS_FIELDS = [
    'robustness_score',          # Overall robustness score (0-100)
    'robustness_recommendation', # Text recommendation (excellent/good/fair/poor)
    'trade_shuffle_score',       # Trade shuffle score component
    'equity_randomization_score',# Equity randomization score component
    'parameter_noise_score',     # Parameter noise score component
]

OPTIONAL_MONTE_CARLO_FIELDS = [
    'mc_max_dd_95_lower',        # Lower bound of 95% CI
    'mc_max_dd_95_upper',        # Upper bound of 95% CI
    'mc_max_dd_99_lower',        # Lower bound of 99% CI
    'mc_max_dd_99_upper',        # Upper bound of 99% CI
    'wc_drawdown_95pct',         # Worst-case drawdown at 95%
    'wc_drawdown_99pct',         # Worst-case drawdown at 99%
    'worst_max_drawdown',        # Worst maximum drawdown
    'median_profit',             # Median profit across simulations
]


def load_json_file(filepath: Path) -> dict:
    """Load and parse JSON file."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"ERROR: Failed to load {filepath}: {e}")
        return None


def check_backtest_result(filepath: Path) -> Tuple[bool, dict]:
    """
    Check a single backtest result file for Monte Carlo and robustness fields.

    Returns:
        Tuple of (passed, details)
        - passed: True if all strategies have required fields
        - details: Dictionary with verification details
    """
    data = load_json_file(filepath)
    if data is None:
        return False, {'error': 'Failed to load file'}

    total_strategies = data.get('total_strategies', 0)
    strategies_passed = data.get('strategies_passed', 0)
    results = data.get('results', [])

    details = {
        'total_strategies': total_strategies,
        'strategies_passed': strategies_passed,
        'results_count': len(results),
        'has_mc_fields': [],
        'missing_mc_fields': [],
        'has_robustness_fields': [],
        'missing_robustness_fields': [],
        'passed': True
    }

    # Check each strategy result
    for idx, result in enumerate(results):
        strategy_name = f"{result.get('symbol', 'Unknown')}_{result.get('timeframe', 'Unknown')}"

        # Check Monte Carlo fields
        missing_mc = []
        has_mc = True
        for field in REQUIRED_MONTE_CARLO_FIELDS:
            if field not in result:
                missing_mc.append(field)
                has_mc = False

        # Check robustness fields
        missing_robustness = []
        has_robustness = True
        for field in REQUIRED_ROBUSTNESS_FIELDS:
            if field not in result:
                missing_robustness.append(field)
                has_robustness = False

        # Track details
        if has_mc:
            details['has_mc_fields'].append(strategy_name)
        else:
            details['missing_mc_fields'].append({
                'strategy': strategy_name,
                'missing': missing_mc
            })
            details['passed'] = False

        if has_robustness:
            details['has_robustness_fields'].append(strategy_name)
        else:
            details['missing_robustness_fields'].append({
                'strategy': strategy_name,
                'missing': missing_robustness
            })
            details['passed'] = False

    return details['passed'], details


def main():
    """Main verification function."""
    # Find all backtest result files
    reports_dir = Path('StrategyFactory/reports')

    if not reports_dir.exists():
        print(f"ERROR: Reports directory not found: {reports_dir}")
        sys.exit(1)

    # Pattern: backtest_results_{category}_{timeframe}.json
    # Also catch backtest_results_{timeframe}.json (old format)
    backtest_files = []
    for pattern in ['backtest_results_*_H1.json', 'backtest_results_*_H4.json', 'backtest_results_*_D1.json']:
        backtest_files.extend(reports_dir.glob(pattern))

    # Filter out timestamped files and debug files
    backtest_files = [
        f for f in backtest_files
        if not any(x in f.name for x in ['20260115', '_debug', 'trailing', '_all_tiers'])
    ]

    # Expected files for all 7 categories × 3 timeframes = 21 files
    expected_categories = [
        'crypto', 'commodities', 'indices',
        'spot_fx_tier1', 'spot_fx_tier2', 'spot_fx_tier3', 'spot_fx_tier4'
    ]
    expected_timeframes = ['H1', 'H4', 'D1']

    expected_files = set()
    for cat in expected_categories:
        for tf in expected_timeframes:
            expected_files.add(f'backtest_results_{cat}_{tf}.json')

    # Check which expected files exist
    found_files = {f.name for f in backtest_files}
    missing_files = expected_files - found_files

    print("=" * 80)
    print("MONTE CARLO AND ROBUSTNESS SCORE VERIFICATION")
    print("=" * 80)

    if missing_files:
        print(f"\n⚠️  WARNING: Missing expected backtest files ({len(missing_files)}):")
        for f in sorted(missing_files):
            print(f"  - {f}")

    print(f"\n📊 Checking {len(backtest_files)} backtest result files...")
    print("=" * 80)

    all_passed = True
    summary = {
        'total_files': len(backtest_files),
        'files_passed': 0,
        'files_failed': 0,
        'total_strategies': 0,
        'strategies_with_mc': 0,
        'strategies_with_robustness': 0,
        'by_category': defaultdict(dict)
    }

    for filepath in sorted(backtest_files):
        passed, details = check_backtest_result(filepath)

        # Extract category and timeframe from filename
        parts = filepath.stem.split('_')
        if len(parts) >= 3:
            category = '_'.join(parts[2:-1])  # Handle categories like 'spot_fx_tier1'
            timeframe = parts[-1]
        else:
            category = 'unknown'
            timeframe = 'unknown'

        # Update summary
        if passed:
            summary['files_passed'] += 1
            status_icon = "✅"
        else:
            summary['files_failed'] += 1
            all_passed = False
            status_icon = "❌"

        summary['total_strategies'] += details['total_strategies']
        summary['strategies_with_mc'] += len(details['has_mc_fields'])
        summary['strategies_with_robustness'] += len(details['has_robustness_fields'])

        # Per-category summary
        summary['by_category'][category][timeframe] = {
            'passed': passed,
            'total': details['total_strategies'],
            'with_mc': len(details['has_mc_fields']),
            'with_robustness': len(details['has_robustness_fields'])
        }

        # Print file result
        print(f"\n{status_icon} {filepath.name}")
        print(f"   Total strategies: {details['total_strategies']}, "
              f"Passed: {details['strategies_passed']}")

        if details['has_mc_fields']:
            print(f"   ✅ Monte Carlo fields: {len(details['has_mc_fields'])} strategies")

        if details['missing_mc_fields']:
            print(f"   ❌ Missing Monte Carlo fields:")
            for item in details['missing_mc_fields']:
                print(f"      - {item['strategy']}: {', '.join(item['missing'])}")

        if details['has_robustness_fields']:
            print(f"   ✅ Robustness fields: {len(details['has_robustness_fields'])} strategies")

        if details['missing_robustness_fields']:
            print(f"   ❌ Missing robustness fields:")
            for item in details['missing_robustness_fields']:
                print(f"      - {item['strategy']}: {', '.join(item['missing'])}")

    # Print overall summary
    print("\n" + "=" * 80)
    print("OVERALL SUMMARY")
    print("=" * 80)

    print(f"\n📁 Files: {summary['files_passed']}/{summary['total_files']} passed")

    if summary['files_failed'] > 0:
        print(f"   ⚠️  {summary['files_failed']} file(s) missing Monte Carlo or robustness data")

    print(f"\n📊 Strategies:")
    print(f"   Total strategies tested: {summary['total_strategies']}")
    print(f"   With Monte Carlo fields: {summary['strategies_with_mc']} "
          f"({summary['strategies_with_mc']/max(summary['total_strategies'], 1)*100:.1f}%)")
    print(f"   With robustness fields: {summary['strategies_with_robustness']} "
          f"({summary['strategies_with_robustness']/max(summary['total_strategies'], 1)*100:.1f}%)")

    # Per-category breakdown
    print(f"\n📈 By Category:")
    for category in sorted(summary['by_category'].keys()):
        print(f"\n   {category}:")
        for timeframe in ['H1', 'H4', 'D1']:
            if timeframe in summary['by_category'][category]:
                data = summary['by_category'][category][timeframe]
                status = "✅" if data['passed'] else "❌"
                print(f"      {timeframe}: {status} "
                      f"(MC: {data['with_mc']}/{data['total']}, "
                      f"Robustness: {data['with_robustness']}/{data['total']})")

    # Final verdict
    print("\n" + "=" * 80)
    if all_passed and summary['strategies_with_mc'] == summary['total_strategies'] and \
       summary['strategies_with_robustness'] == summary['total_strategies']:
        print("✅ VERIFICATION PASSED: All backtest results include Monte Carlo simulations "
              "and robustness scores")
        print("=" * 80)
        return 0
    else:
        print("❌ VERIFICATION FAILED: Some backtest results are missing Monte Carlo "
              "simulations or robustness scores")
        print("=" * 80)
        return 1


if __name__ == '__main__':
    sys.exit(main())
