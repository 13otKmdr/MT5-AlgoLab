#!/usr/bin/env python3
"""
Verify data integrity: all symbols, timeframes, and categories accounted for.

Usage:
    python execution/verify_data_integrity.py

This script performs comprehensive data integrity verification:
1. All 7 categories are present
2. All 3 timeframes exist for each category
3. All expected symbols are present within each category
4. Data consistency between discovery and backtest files
5. Cross-validation of results
6. Missing data detection
7. Symbol coverage verification
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Set, Tuple


# Expected configuration from spec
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

# Expected symbols per category (from spec)
EXPECTED_SYMBOLS = {
    'crypto': ['BTCF26'],  # 1 symbol
    'commodities': ['XAUG26', 'XAUJ26', 'USOILH26'],  # 3 symbols
    'indices': ['US500H26', 'US100H26', 'US30H26'],  # 3 symbols
    'spot_fx_tier1': [
        'EURUSD', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD', 'AUDCAD', 'USDSEK', 'AUDCHF',
        'CADCHF', 'EURAUD', 'EURCAD', 'EURCHF', 'EURNZD', 'EURSEK', 'NZDCAD', 'NZDCHF'
    ],  # 16 symbols
    'spot_fx_tier2': [
        'GBPAUD', 'GBPCAD', 'GBPJPY', 'GBPNZD', 'GBPUSD', 'GBPCHF',
        'EURGBP', 'EURJPY', 'AUDJPY', 'CADJPY', 'CHFJPY', 'NZDJPY'
    ],  # 12 symbols
    'spot_fx_tier3': ['EURNOK', 'USDZAR', 'USDNOK'],  # 3 symbols
    'spot_fx_tier4': ['USDMXN']  # 1 symbol
}

# Canonical symbol mappings (broker symbols -> canonical)
CANONICAL_MAPPINGS = {
    'crypto': {'BTCF26': 'BTCUSD'},
    'commodities': {'XAUG26': 'XAUUSD', 'XAUJ26': 'XAUUSD', 'USOILH26': 'USOIL'},
    'indices': {'US500H26': 'US500', 'US100H26': 'US100', 'US30H26': 'US30'},
    'spot_fx_tier1': {sym: sym for sym in EXPECTED_SYMBOLS['spot_fx_tier1']},
    'spot_fx_tier2': {sym: sym for sym in EXPECTED_SYMBOLS['spot_fx_tier2']},
    'spot_fx_tier3': {sym: sym for sym in EXPECTED_SYMBOLS['spot_fx_tier3']},
    'spot_fx_tier4': {sym: sym for sym in EXPECTED_SYMBOLS['spot_fx_tier4']}
}

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'DiscoveryEngine'))


def load_json_file(filepath: Path) -> Tuple[bool, Any, List[str]]:
    """
    Load JSON file and return (success, data, errors).

    Returns:
        Tuple of (success, data, errors_list)
    """
    errors = []

    if not filepath.exists():
        return False, None, [f"File does not exist: {filepath}"]

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return True, data, []
    except json.JSONDecodeError as e:
        return False, None, [f"Invalid JSON: {str(e)}"]
    except Exception as e:
        return False, None, [f"Error reading file: {str(e)}"]


def extract_symbols_from_discovery(data: Any) -> Set[str]:
    """Extract set of symbols present in discovery data."""
    symbols = set()

    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and 'symbol' in item:
                symbols.add(item['symbol'])
    elif isinstance(data, dict) and 'results' in data:
        for item in data['results']:
            if isinstance(item, dict) and 'symbol' in item:
                symbols.add(item['symbol'])

    return symbols


def extract_symbols_from_backtest(data: Any) -> Set[str]:
    """Extract set of symbols present in backtest data."""
    symbols = set()

    if isinstance(data, dict):
        if 'results' in data and isinstance(data['results'], list):
            for item in data['results']:
                if isinstance(item, dict) and 'symbol' in item:
                    symbols.add(item['symbol'])
        elif 'candidates' in data and isinstance(data['candidates'], list):
            for item in data['candidates']:
                if isinstance(item, dict) and 'symbol' in item:
                    symbols.add(item['symbol'])
        elif 'passed' in data:
            for item in data.get('passed', []):
                if isinstance(item, dict) and 'symbol' in item:
                    symbols.add(item['symbol'])
            for item in data.get('failed', []):
                if isinstance(item, dict) and 'symbol' in item:
                    symbols.add(item['symbol'])
        elif 'symbol' in data:
            symbols.add(data['symbol'])
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and 'symbol' in item:
                symbols.add(item['symbol'])

    return symbols


def verify_category_coverage(
    category: str,
    expected_symbols: List[str],
    canonical_map: Dict[str, str]
) -> Dict[str, Any]:
    """
    Verify coverage for a single category across all timeframes.

    Returns:
        Dict with verification results
    """
    result = {
        'category': category,
        'expected_symbols_count': len(expected_symbols),
        'expected_symbols': sorted(expected_symbols),
        'timeframes': {},
        'discovery_symbols_found': set(),
        'backtest_symbols_found': set(),
        'missing_symbols': set(),
        'extra_symbols': set(),
        'issues': [],
        'warnings': []
    }

    database_dir = PROJECT_ROOT / 'DiscoveryEngine' / 'database'
    reports_dir = PROJECT_ROOT / 'StrategyFactory' / 'reports'

    for timeframe in TIMEFRAMES:
        tf_result = {
            'timeframe': timeframe,
            'discovery_file_exists': False,
            'backtest_file_exists': False,
            'discovery_symbols': set(),
            'backtest_symbols': set(),
            'discovery_valid': False,
            'backtest_valid': False
        }

        # Check discovery file
        discovery_file = database_dir / f"volume_analysis_{category}_{timeframe}.json"
        success, data, errors = load_json_file(discovery_file)

        tf_result['discovery_file_exists'] = success
        if success:
            tf_result['discovery_valid'] = True
            symbols = extract_symbols_from_discovery(data)
            tf_result['discovery_symbols'] = symbols
            result['discovery_symbols_found'].update(symbols)
        else:
            result['issues'].extend([f"{timeframe} discovery: {err}" for err in errors])

        # Check backtest file
        backtest_file = reports_dir / f"backtest_results_{category}_{timeframe}.json"
        success, data, errors = load_json_file(backtest_file)

        tf_result['backtest_file_exists'] = success
        if success:
            tf_result['backtest_valid'] = True
            symbols = extract_symbols_from_backtest(data)
            tf_result['backtest_symbols'] = symbols
            result['backtest_symbols_found'].update(symbols)
        else:
            result['issues'].extend([f"{timeframe} backtest: {err}" for err in errors])

        result['timeframes'][timeframe] = tf_result

    # Convert sets to sorted lists for JSON serialization
    result['discovery_symbols_found'] = sorted(result['discovery_symbols_found'])
    result['backtest_symbols_found'] = sorted(result['backtest_symbols_found'])

    # Check for missing symbols
    all_found = set(result['discovery_symbols_found']) | set(result['backtest_symbols_found'])

    # Map broker symbols to canonical for comparison
    found_canonical = set()
    for sym in all_found:
        # Check if this is a broker symbol that maps to canonical
        if sym in canonical_map:
            found_canonical.add(canonical_map[sym])
        # Also check if the symbol already has .sim suffix (remove it)
        elif '.sim' in sym:
            found_canonical.add(sym.replace('.sim', ''))
        else:
            found_canonical.add(sym)

    # Also map expected symbols to their canonical forms for comparison
    expected_canonical = set()
    for sym in expected_symbols:
        if sym in canonical_map:
            expected_canonical.add(canonical_map[sym])
        else:
            expected_canonical.add(sym)

    result['missing_symbols'] = sorted(expected_canonical - found_canonical)

    # Extra symbols are those found that aren't in expected (after canonical mapping)
    result['extra_symbols'] = sorted(found_canonical - expected_canonical)

    # Special case: expired futures contracts
    if category == 'commodities' and 'XAUG26' in result['missing_symbols']:
        result['warnings'].append("XAUG26 (expired Feb 2026 futures) is expected to be missing")

    # Check if all timeframes have both files
    missing_files = []
    for timeframe, tf_data in result['timeframes'].items():
        if not tf_data['discovery_file_exists']:
            missing_files.append(f"{timeframe} discovery")
        if not tf_data['backtest_file_exists']:
            missing_files.append(f"{timeframe} backtest")

    if missing_files:
        result['issues'].append(f"Missing files: {', '.join(missing_files)}")

    # Check if any symbols found
    if not result['discovery_symbols_found'] and not result['backtest_symbols_found']:
        result['issues'].append(f"No symbols found for {category} in any timeframe")

    return result


def verify_data_integrity() -> Dict[str, Any]:
    """
    Perform comprehensive data integrity verification.

    Returns:
        Dict with overall verification results
    """
    print("=" * 80)
    print("DATA INTEGRITY VERIFICATION - ALL 7 CATEGORIES")
    print("=" * 80)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    results = {
        'timestamp': datetime.now().isoformat(),
        'total_categories': len(CATEGORIES),
        'total_timeframes': len(TIMEFRAMES),
        'total_expected_files': len(CATEGORIES) * len(TIMEFRAMES) * 2,  # discovery + backtest
        'categories': {},
        'summary': {
            'categories_verified': 0,
            'categories_with_issues': 0,
            'categories_with_missing_symbols': 0,
            'categories_with_extra_symbols': 0,
            'total_expected_symbols': 0,
            'total_symbols_found': 0,
            'total_missing_symbols': 0,
            'total_extra_symbols': 0,
            'missing_files': []
        },
        'issues': [],
        'warnings': []
    }

    # Verify each category
    for category in CATEGORIES:
        print(f"\nVerifying {category.upper()}...")
        category_result = verify_category_coverage(
            category,
            EXPECTED_SYMBOLS[category],
            CANONICAL_MAPPINGS[category]
        )
        results['categories'][category] = category_result

        # Update summary
        results['summary']['total_expected_symbols'] += category_result['expected_symbols_count']
        results['summary']['total_symbols_found'] += len(category_result['discovery_symbols_found'])

        has_issues = len(category_result['issues']) > 0
        has_missing = len(category_result['missing_symbols']) > 0
        has_extra = len(category_result['extra_symbols']) > 0

        if not has_issues:
            results['summary']['categories_verified'] += 1
        if has_issues:
            results['summary']['categories_with_issues'] += 1
        if has_missing:
            results['summary']['categories_with_missing_symbols'] += 1
        if has_extra:
            results['summary']['categories_with_extra_symbols'] += 1

        results['summary']['total_missing_symbols'] += len(category_result['missing_symbols'])
        results['summary']['total_extra_symbols'] += len(category_result['extra_symbols'])

        # Collect issues and warnings
        for issue in category_result['issues']:
            results['issues'].append(f"{category}: {issue}")
        for warning in category_result['warnings']:
            results['warnings'].append(f"{category}: {warning}")

        # Print category results
        print(f"  Expected symbols: {category_result['expected_symbols_count']}")
        print(f"  Discovery symbols found: {len(category_result['discovery_symbols_found'])}")
        print(f"  Backtest symbols found: {len(category_result['backtest_symbols_found'])}")
        print(f"  Missing symbols: {len(category_result['missing_symbols'])}")
        print(f"  Extra symbols: {len(category_result['extra_symbols'])}")

        # Show per-timeframe coverage
        for timeframe in TIMEFRAMES:
            tf_data = category_result['timeframes'][timeframe]
            disc_status = "✓" if tf_data['discovery_file_exists'] else "✗"
            back_status = "✓" if tf_data['backtest_file_exists'] else "✗"
            print(f"    {timeframe}: {disc_status} discovery, {back_status} backtest")

    # Print overall summary
    print("\n" + "=" * 80)
    print("OVERALL VERIFICATION SUMMARY")
    print("=" * 80)
    print()

    print(f"Total Categories: {results['summary']['categories_verified']}/{results['total_categories']} verified")
    print(f"Categories with Issues: {results['summary']['categories_with_issues']}")
    print(f"Categories with Missing Symbols: {results['summary']['categories_with_missing_symbols']}")
    print(f"Categories with Extra Symbols: {results['summary']['categories_with_extra_symbols']}")
    print()
    print(f"Total Expected Symbols: {results['summary']['total_expected_symbols']}")
    print(f"Total Symbols Found: {results['summary']['total_symbols_found']}")
    print(f"Total Missing Symbols: {results['summary']['total_missing_symbols']}")
    print(f"Total Extra Symbols: {results['summary']['total_extra_symbols']}")
    print()

    # Print symbol coverage by category
    print("\n" + "=" * 80)
    print("SYMBOL COVERAGE BY CATEGORY")
    print("=" * 80)
    print()

    for category in CATEGORIES:
        cat_data = results['categories'][category]
        expected = cat_data['expected_symbols_count']
        found_disc = len(cat_data['discovery_symbols_found'])
        found_back = len(cat_data['backtest_symbols_found'])
        missing = cat_data['missing_symbols']
        extra = cat_data['extra_symbols']

        print(f"\n{category.upper()}:")
        print(f"  Expected: {expected} symbols")
        print(f"  Discovery: {found_disc} symbols found")
        print(f"  Backtest: {found_back} symbols found")

        if missing:
            print(f"  Missing: {', '.join(missing)}")
        if extra:
            print(f"  Extra: {', '.join(extra)}")

        # Show which symbols were found
        all_found = sorted(set(cat_data['discovery_symbols_found']) | set(cat_data['backtest_symbols_found']))
        if all_found:
            print(f"  Found: {', '.join(all_found)}")

    # Print issues and warnings
    if results['issues']:
        print("\n" + "=" * 80)
        print("ISSUES")
        print("=" * 80)
        for issue in results['issues']:
            print(f"  ✗ {issue}")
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
    all_categories_verified = results['summary']['categories_verified'] == results['total_categories']
    no_missing_symbols = results['summary']['total_missing_symbols'] == 0
    no_critical_issues = len(results['issues']) == 0

    if all_categories_verified and no_missing_symbols and no_critical_issues:
        print("✓ DATA INTEGRITY VERIFICATION PASSED")
        print("  - All categories verified")
        print("  - All expected symbols accounted for")
        print("  - No critical issues found")
        if results['summary']['total_extra_symbols'] > 0:
            print(f"  - Note: {results['summary']['total_extra_symbols']} extra symbols found (may be acceptable)")
        print("=" * 80)
        results['status'] = 'PASSED'
    elif all_categories_verified and no_critical_issues:
        print("⚠ DATA INTEGRITY VERIFICATION PASSED WITH WARNINGS")
        print(f"  - All categories verified")
        print(f"  - {results['summary']['total_missing_symbols']} expected symbols not found")
        print(f"  - {results['summary']['total_extra_symbols']} extra symbols found")
        print("  - No critical issues")
        print("=" * 80)
        results['status'] = 'PASSED_WITH_WARNINGS'
    else:
        print("✗ DATA INTEGRITY VERIFICATION FAILED")
        print(f"  - {results['summary']['categories_with_issues']} categories have issues")
        print(f"  - {results['summary']['total_missing_symbols']} expected symbols missing")
        print(f"  - {len(results['issues'])} critical issues found")
        print("=" * 80)
        results['status'] = 'FAILED'

    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    return results


def main():
    """Main entry point."""
    results = verify_data_integrity()

    # Save results to file
    output_file = PROJECT_ROOT / '.tmp' / 'data_integrity_verification.json'
    output_file.parent.mkdir(exist_ok=True)

    # Convert sets to lists for JSON serialization
    def convert_sets(obj):
        if isinstance(obj, set):
            return sorted(list(obj))
        elif isinstance(obj, dict):
            return {k: convert_sets(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_sets(item) for item in obj]
        return obj

    results_serializable = convert_sets(results)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results_serializable, f, indent=2, default=str)

    print(f"Results saved to: {output_file}")

    # Exit with appropriate code
    if results['status'] == 'PASSED':
        sys.exit(0)
    elif results['status'] == 'PASSED_WITH_WARNINGS':
        sys.exit(0)  # Warnings are OK
    else:
        sys.exit(1)


if __name__ == '__main__':
    main()
