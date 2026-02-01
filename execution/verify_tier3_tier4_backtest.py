#!/usr/bin/env python3
"""
Verify Strategy Factory backtest results for spot_fx_tier3 and tier4.
Validates JSON structure and required fields.
"""

import json
from pathlib import Path


def verify_backtest_file(filepath):
    """Verify a single backtest file."""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)

        # Check required fields
        required_fields = ['generated', 'timeframe', 'config', 'total_strategies', 'strategies_passed', 'results']
        missing_fields = [field for field in required_fields if field not in data]

        if missing_fields:
            return False, f"Missing fields: {missing_fields}"

        # Validate config
        if 'is_ratio' not in data['config'] or 'mc_iterations' not in data['config']:
            return False, "Missing config fields (is_ratio, mc_iterations)"

        # Validate results is a list
        if not isinstance(data['results'], list):
            return False, "Results field is not a list"

        return True, "Valid"

    except json.JSONDecodeError as e:
        return False, f"Invalid JSON: {e}"
    except Exception as e:
        return False, f"Error: {e}"


def main():
    """Main verification function."""
    print("\n" + "="*70)
    print("VERIFICATION: TIER3 & TIER4 BACKTEST RESULTS")
    print("="*70 + "\n")

    categories = [
        ('spot_fx_tier3', ['H1', 'H4', 'D1']),
        ('spot_fx_tier4', ['H1', 'H4', 'D1'])
    ]

    total_files = 0
    valid_files = 0
    total_tested = 0
    total_passed = 0

    for category, timeframes in categories:
        print(f"\n{category.upper()}:")
        print("-" * 70)

        for tf in timeframes:
            filepath = Path(f"StrategyFactory/reports/backtest_results_{category}_{tf}.json")
            total_files += 1

            if not filepath.exists():
                print(f"  {tf}: FILE NOT FOUND")
                continue

            is_valid, message = verify_backtest_file(filepath)

            if is_valid:
                valid_files += 1
                with open(filepath, 'r') as f:
                    data = json.load(f)
                tested = data.get('total_strategies', 0)
                passed = data.get('strategies_passed', 0)
                total_tested += tested
                total_passed += passed

                status = "✓ VALID"
                print(f"  {tf}: {status} - {tested} tested, {passed} passed")
            else:
                print(f"  {tf}: ✗ INVALID - {message}")

    print(f"\n{'='*70}")
    print(f"SUMMARY:")
    print(f"  Total Files: {total_files}")
    print(f"  Valid Files: {valid_files}")
    print(f"  Total Strategies Tested: {total_tested}")
    print(f"  Total Strategies Passed: {total_passed}")
    print(f"  Overall Pass Rate: {total_passed/total_tested*100 if total_tested > 0 else 0:.1f}%")

    if valid_files == total_files:
        print(f"\n✓ ALL FILES VALID")
    else:
        print(f"\n✗ SOME FILES INVALID")

    print(f"{'='*70}\n")


if __name__ == "__main__":
    main()
