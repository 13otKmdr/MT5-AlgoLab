#!/usr/bin/env python3
"""
Validate all 21 backtest result files for JSON validity and structure.

Usage:
    python execution/validate_all_backtest_files.py

This script validates:
1. All 21 backtest result files exist
2. All files contain valid JSON
3. All files have proper structure
4. Summary statistics across all categories
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


# Define all expected backtest files (7 categories × 3 timeframes = 21 files)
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


def check_backtest_file(filepath: Path) -> Dict[str, Any]:
    """
    Validate a single backtest result file.

    Returns:
        Dict with validation results
    """
    result = {
        'file': str(filepath),
        'exists': False,
        'valid_json': False,
        'has_data': False,
        'size_bytes': 0,
        'strategies_tested': 0,
        'strategies_passed': 0,
        'total_trades': 0,
        'errors': [],
        'warnings': []
    }

    # Check if file exists
    if not filepath.exists():
        result['errors'].append(f"File does not exist: {filepath}")
        return result

    result['exists'] = True
    result['size_bytes'] = filepath.stat().st_size

    # Check for empty file
    if result['size_bytes'] < 10:
        result['warnings'].append(f"File is very small ({result['size_bytes']} bytes)")
        # Try to parse anyway

    # Try to load JSON
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        result['valid_json'] = True
    except json.JSONDecodeError as e:
        result['errors'].append(f"Invalid JSON: {str(e)}")
        return result
    except Exception as e:
        result['errors'].append(f"Error reading file: {str(e)}")
        return result

    # Check structure - backtest files can have different structures
    if isinstance(data, dict):
        # Check for top-level summary fields first
        if 'total_strategies' in data:
            try:
                result['strategies_tested'] = int(data['total_strategies'])
            except (ValueError, TypeError):
                pass

        if 'strategies_passed' in data:
            try:
                result['strategies_passed'] = int(data['strategies_passed'])
            except (ValueError, TypeError):
                pass

        # Most common structure - dict with 'results' key
        if 'results' in data and isinstance(data['results'], list):
            result['has_data'] = True
            results_list = data['results']

            # If we didn't get total_strategies from top level, use list length
            if result['strategies_tested'] == 0:
                result['strategies_tested'] = len(results_list)

            # Count passed strategies and trades
            total_trades = 0

            for strategy in results_list:
                if isinstance(strategy, dict):
                    # Check if strategy passed
                    if strategy.get('passed', False) or strategy.get('is_valid', False):
                        # Only increment if we haven't already set it from top level
                        if 'strategies_passed' not in data:
                            result['strategies_passed'] += 1

                    # Count trades - check for both 'trades' and 'total_trades' fields
                    trades = None
                    if 'trades' in strategy:
                        trades = strategy['trades']
                    elif 'total_trades' in strategy:
                        trades = strategy['total_trades']
                    elif 'trade_count' in strategy:
                        trades = strategy['trade_count']

                    if trades is not None:
                        try:
                            total_trades += int(trades)
                        except (ValueError, TypeError):
                            pass

            result['total_trades'] = total_trades

        # Alternative structure - dict with 'candidates' or 'strategies' key
        elif 'candidates' in data and isinstance(data['candidates'], list):
            result['has_data'] = True
            results_list = data['candidates']
            result['strategies_tested'] = len(results_list)

            passed_count = 0
            total_trades = 0

            for strategy in results_list:
                if isinstance(strategy, dict):
                    if strategy.get('passed', False) or strategy.get('is_valid', False):
                        passed_count += 1

                    # Check for both 'trades' and 'total_trades' fields
                    trades = strategy.get('trades') or strategy.get('total_trades') or strategy.get('trade_count')
                    if trades is not None:
                        try:
                            total_trades += int(trades)
                        except (ValueError, TypeError):
                            pass

            result['strategies_passed'] = passed_count
            result['total_trades'] = total_trades

        # Alternative structure - dict with 'passed' and 'failed' keys
        elif 'passed' in data or 'failed' in data:
            result['has_data'] = True

            passed_count = 0
            failed_count = 0
            total_trades = 0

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

            if 'failed' in data and isinstance(data['failed'], list):
                failed_count = len(data['failed'])

            result['strategies_tested'] = passed_count + failed_count
            result['strategies_passed'] = passed_count
            result['total_trades'] = total_trades

        # Alternative structure - flat dict with summary stats
        elif any(key in data for key in ['total_trades', 'win_rate', 'profit_factor', 'trades']):
            result['has_data'] = True
            result['strategies_tested'] = 1  # Single strategy result

            if data.get('passed', False) or data.get('is_valid', False):
                result['strategies_passed'] = 1

            # Check for both 'trades' and 'total_trades' fields
            trades = data.get('trades') or data.get('total_trades') or data.get('trade_count')
            if trades is not None:
                try:
                    result['total_trades'] = int(trades)
                except (ValueError, TypeError):
                    pass

        else:
            result['warnings'].append(f"Dictionary structure but no recognized keys found: {list(data.keys())[:5]}")

    elif isinstance(data, list):
        # List structure - list of strategy results
        result['has_data'] = True
        result['strategies_tested'] = len(data)

        passed_count = 0
        total_trades = 0

        for strategy in data:
            if isinstance(strategy, dict):
                if strategy.get('passed', False) or strategy.get('is_valid', False):
                    passed_count += 1

                # Check for both 'trades' and 'total_trades' fields
                trades = strategy.get('trades') or strategy.get('total_trades') or strategy.get('trade_count')
                if trades is not None:
                    try:
                        total_trades += int(trades)
                    except (ValueError, TypeError):
                        pass

        result['strategies_passed'] = passed_count
        result['total_trades'] = total_trades

    else:
        result['errors'].append(f"Unexpected root element type: {type(data).__name__}")
        return result

    return result


def validate_all_backtest_files() -> Dict[str, Any]:
    """
    Validate all 21 backtest result files.

    Returns:
        Dict with overall validation results
    """
    print("=" * 80)
    print("BACKTEST FILES VALIDATION - ALL 21 FILES")
    print("=" * 80)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    reports_dir = PROJECT_ROOT / 'StrategyFactory' / 'reports'

    results = {
        'total_files': 0,
        'existing_files': 0,
        'valid_json_files': 0,
        'files_with_data': 0,
        'total_strategies_tested': 0,
        'total_strategies_passed': 0,
        'total_trades': 0,
        'categories': {},
        'files': [],
        'errors': [],
        'warnings': []
    }

    # Expected files: 7 categories × 3 timeframes
    expected_files = []
    for category in CATEGORIES:
        for timeframe in TIMEFRAMES:
            filename = f"backtest_results_{category}_{timeframe}.json"
            filepath = reports_dir / filename
            expected_files.append((category, timeframe, filepath))

    results['total_files'] = len(expected_files)

    # Validate each file
    for category, timeframe, filepath in expected_files:
        file_result = check_backtest_file(filepath)
        file_result['category'] = category
        file_result['timeframe'] = timeframe

        results['files'].append(file_result)

        # Update counters
        if file_result['exists']:
            results['existing_files'] += 1
        if file_result['valid_json']:
            results['valid_json_files'] += 1
        if file_result['has_data']:
            results['files_with_data'] += 1
            results['total_strategies_tested'] += file_result['strategies_tested']
            results['total_strategies_passed'] += file_result['strategies_passed']
            results['total_trades'] += file_result['total_trades']

        # Track by category
        if category not in results['categories']:
            results['categories'][category] = {
                'files': [],
                'total_strategies_tested': 0,
                'total_strategies_passed': 0,
                'total_trades': 0,
                'valid_files': 0
            }

        results['categories'][category]['files'].append(file_result)
        if file_result['valid_json']:
            results['categories'][category]['valid_files'] += 1
            results['categories'][category]['total_strategies_tested'] += file_result['strategies_tested']
            results['categories'][category]['total_strategies_passed'] += file_result['strategies_passed']
            results['categories'][category]['total_trades'] += file_result['total_trades']

        # Collect errors and warnings
        if file_result['errors']:
            results['errors'].extend([f"{category}/{timeframe}: {err}" for err in file_result['errors']])
        if file_result['warnings']:
            results['warnings'].extend([f"{category}/{timeframe}: {warn}" for warn in file_result['warnings']])

    # Print summary by category
    print("\n" + "=" * 80)
    print("VALIDATION SUMMARY BY CATEGORY")
    print("=" * 80)
    print()

    for category in CATEGORIES:
        cat_data = results['categories'][category]
        pass_rate = 0
        if cat_data['total_strategies_tested'] > 0:
            pass_rate = 100 * cat_data['total_strategies_passed'] / cat_data['total_strategies_tested']

        print(f"\n{category.upper()}:")
        print(f"  Valid Files: {cat_data['valid_files']}/3")
        print(f"  Strategies Tested: {cat_data['total_strategies_tested']}")
        print(f"  Strategies Passed: {cat_data['total_strategies_passed']} ({pass_rate:.1f}%)")
        print(f"  Total Trades: {cat_data['total_trades']}")

        # Show per-timeframe details
        for file_result in cat_data['files']:
            status = "✓" if file_result['valid_json'] else "✗"
            size_kb = file_result['size_bytes'] / 1024
            pass_rate_tf = 0
            if file_result['strategies_tested'] > 0:
                pass_rate_tf = 100 * file_result['strategies_passed'] / file_result['strategies_tested']

            print(f"    {status} {file_result['timeframe']}: {file_result['strategies_tested']} tested, "
                  f"{file_result['strategies_passed']} passed ({pass_rate_tf:.1f}%), "
                  f"{file_result['total_trades']} trades, {size_kb:.1f} KB")

    # Print overall summary
    print("\n" + "=" * 80)
    print("OVERALL VALIDATION SUMMARY")
    print("=" * 80)
    print()
    print(f"Total Files Expected: {results['total_files']}")
    print(f"Files Existing: {results['existing_files']}/{results['total_files']} "
          f"({100*results['existing_files']/results['total_files']:.1f}%)")
    print(f"Valid JSON Files: {results['valid_json_files']}/{results['total_files']} "
          f"({100*results['valid_json_files']/results['total_files']:.1f}%)")
    print(f"Files with Data: {results['files_with_data']}/{results['total_files']}")
    print()
    print(f"Total Strategies Tested: {results['total_strategies_tested']}")
    print(f"Total Strategies Passed: {results['total_strategies_passed']}")

    overall_pass_rate = 0
    if results['total_strategies_tested'] > 0:
        overall_pass_rate = 100 * results['total_strategies_passed'] / results['total_strategies_tested']
    print(f"Overall Pass Rate: {overall_pass_rate:.1f}%")

    print(f"Total Trades: {results['total_trades']}")
    print()

    # Print errors and warnings
    if results['errors']:
        print("\n" + "=" * 80)
        print("ERRORS")
        print("=" * 80)
        for error in results['errors']:
            print(f"  ✗ {error}")
        print()

    if results['warnings']:
        print("\n" + "=" * 80)
        print("WARNINGS")
        print("=" * 80)
        for warning in results['warnings']:
            print(f"  ⚠ {warning}")
        print()

    # Final verdict
    print("=" * 80)
    if results['valid_json_files'] == results['total_files'] and not results['errors']:
        print("✓ VALIDATION PASSED - All 21 backtest files are valid")
        print("=" * 80)
        results['status'] = 'PASSED'
    else:
        print("✗ VALIDATION FAILED - Some files have errors")
        print("=" * 80)
        results['status'] = 'FAILED'

    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    return results


def main():
    """Main entry point."""
    results = validate_all_backtest_files()

    # Save results to file
    output_file = PROJECT_ROOT / '.tmp' / 'all_backtest_files_validation.json'
    output_file.parent.mkdir(exist_ok=True)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_file}")

    # Exit with appropriate code
    sys.exit(0 if results['status'] == 'PASSED' else 1)


if __name__ == '__main__':
    main()
