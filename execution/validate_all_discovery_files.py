#!/usr/bin/env python3
"""
Validate all 21 discovery result files for JSON validity and structure.

Usage:
    python execution/validate_all_discovery_files.py

This script validates:
1. All 21 discovery database files exist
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


# Define all expected discovery files (7 categories × 3 timeframes = 21 files)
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


def check_discovery_file(filepath: Path) -> Dict[str, Any]:
    """
    Validate a single discovery result file.

    Returns:
        Dict with validation results
    """
    result = {
        'file': str(filepath),
        'exists': False,
        'valid_json': False,
        'has_data': False,
        'size_bytes': 0,
        'candidates_count': 0,
        'total_signals': 0,
        'symbols_count': 0,
        'errors': [],
        'warnings': []
    }

    # Check if file exists
    if not filepath.exists():
        result['errors'].append(f"File does not exist: {filepath}")
        return result

    result['exists'] = True
    result['size_bytes'] = filepath.stat().st_size

    # Check for empty file (special case for tier4_D1)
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

    # Check structure - discovery files have list as root element
    if isinstance(data, list):
        # This is the expected structure for discovery database files
        result['has_data'] = True
        result['candidates_count'] = len(data)

        # Count signals and symbols
        seen_symbols = set()
        total_signals = 0

        for candidate in data:
            if isinstance(candidate, dict):
                # Count signals - field is 'combined_signal_count' in discovery files
                if 'combined_signal_count' in candidate:
                    try:
                        total_signals += int(candidate['combined_signal_count'])
                    except (ValueError, TypeError):
                        pass
                elif 'total_trades' in candidate:
                    try:
                        total_signals += int(candidate['total_trades'])
                    except (ValueError, TypeError):
                        pass

                # Track symbols
                if 'symbol' in candidate:
                    seen_symbols.add(candidate['symbol'])

        result['total_signals'] = total_signals
        result['symbols_count'] = len(seen_symbols)

    elif isinstance(data, dict):
        # Alternative structure with 'results' key
        result['has_data'] = True

        if 'results' in data and isinstance(data['results'], list):
            result['candidates_count'] = len(data['results'])

            # Count signals and symbols
            seen_symbols = set()
            total_signals = 0

            for candidate in data['results']:
                if isinstance(candidate, dict):
                    # Count signals - field is 'combined_signal_count' in discovery files
                    if 'combined_signal_count' in candidate:
                        try:
                            total_signals += int(candidate['combined_signal_count'])
                        except (ValueError, TypeError):
                            pass
                    elif 'total_trades' in candidate:
                        try:
                            total_signals += int(candidate['total_trades'])
                        except (ValueError, TypeError):
                            pass

                    # Track symbols
                    if 'symbol' in candidate:
                        seen_symbols.add(candidate['symbol'])

            result['total_signals'] = total_signals
            result['symbols_count'] = len(seen_symbols)
        else:
            result['warnings'].append("Dictionary structure but no 'results' key found")
    else:
        result['errors'].append(f"Unexpected root element type: {type(data).__name__}")
        return result

    return result


def validate_all_discovery_files() -> Dict[str, Any]:
    """
    Validate all 21 discovery result files.

    Returns:
        Dict with overall validation results
    """
    print("=" * 80)
    print("DISCOVERY FILES VALIDATION - ALL 21 FILES")
    print("=" * 80)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    database_dir = PROJECT_ROOT / 'DiscoveryEngine' / 'database'

    results = {
        'total_files': 0,
        'existing_files': 0,
        'valid_json_files': 0,
        'files_with_data': 0,
        'total_candidates': 0,
        'total_signals': 0,
        'total_symbols': 0,
        'categories': {},
        'files': [],
        'errors': [],
        'warnings': []
    }

    # Expected files: 7 categories × 3 timeframes
    expected_files = []
    for category in CATEGORIES:
        for timeframe in TIMEFRAMES:
            filename = f"volume_analysis_{category}_{timeframe}.json"
            filepath = database_dir / filename
            expected_files.append((category, timeframe, filepath))

    results['total_files'] = len(expected_files)

    # Validate each file
    for category, timeframe, filepath in expected_files:
        file_result = check_discovery_file(filepath)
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
            results['total_candidates'] += file_result['candidates_count']
            results['total_signals'] += file_result['total_signals']
            results['total_symbols'] += file_result['symbols_count']

        # Track by category
        if category not in results['categories']:
            results['categories'][category] = {
                'files': [],
                'total_candidates': 0,
                'total_signals': 0,
                'total_symbols': 0,
                'valid_files': 0
            }

        results['categories'][category]['files'].append(file_result)
        if file_result['valid_json']:
            results['categories'][category]['valid_files'] += 1
            results['categories'][category]['total_candidates'] += file_result['candidates_count']
            results['categories'][category]['total_signals'] += file_result['total_signals']
            results['categories'][category]['total_symbols'] += file_result['symbols_count']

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
        print(f"\n{category.upper()}:")
        print(f"  Valid Files: {cat_data['valid_files']}/3")
        print(f"  Candidates: {cat_data['total_candidates']:,}")
        print(f"  Signals: {cat_data['total_signals']:,}")
        print(f"  Symbols: {cat_data['total_symbols']}")

        # Show per-timeframe details
        for file_result in cat_data['files']:
            status = "✓" if file_result['valid_json'] else "✗"
            size_kb = file_result['size_bytes'] / 1024
            print(f"    {status} {file_result['timeframe']}: {file_result['candidates_count']} candidates, "
                  f"{file_result['total_signals']} signals, {size_kb:.1f} KB")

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
    print(f"Total Candidates: {results['total_candidates']:,}")
    print(f"Total Signals: {results['total_signals']:,}")
    print(f"Total Unique Symbols: {results['total_symbols']}")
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
        print("✓ VALIDATION PASSED - All 21 discovery files are valid")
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
    results = validate_all_discovery_files()

    # Save results to file
    output_file = PROJECT_ROOT / '.tmp' / 'all_discovery_files_validation.json'
    output_file.parent.mkdir(exist_ok=True)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_file}")

    # Exit with appropriate code
    sys.exit(0 if results['status'] == 'PASSED' else 1)


if __name__ == '__main__':
    main()
