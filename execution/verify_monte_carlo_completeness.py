#!/usr/bin/env python3
"""
Comprehensive verification of Monte Carlo and robustness score completeness
in all Strategy Factory backtest results.

This script performs a deep analysis of:
1. File timestamps and data consistency
2. Monte Carlo field presence
3. Robustness score field presence
4. Identification of outdated results
5. Recommendations for remediation
"""
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
from collections import defaultdict


# Required enhanced Monte Carlo and robustness fields
ENHANCED_MONTE_CARLO_FIELDS = [
    'mc_risk_of_ruin',
    'mc_max_dd_95_lower',
    'mc_max_dd_95_upper',
    'mc_max_dd_99_lower',
    'mc_max_dd_99_upper',
    'wc_drawdown_95pct',
    'wc_drawdown_99pct',
    'worst_max_drawdown',
    'median_profit',
]

ROBUSTNESS_SCORE_FIELDS = [
    'robustness_score',
    'robustness_recommendation',
    'trade_shuffle_score',
    'equity_randomization_score',
    'parameter_noise_score',
]

# Legacy Monte Carlo fields (from older implementation)
LEGACY_MONTE_CARLO_FIELDS = [
    'mc_risk_of_ruin',
    'mc_max_dd_95',
]


def analyze_backtest_file(filepath: Path) -> Dict:
    """Analyze a single backtest result file."""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
    except Exception as e:
        return {
            'error': str(e),
            'file': str(filepath)
        }

    # File metadata
    file_stat = filepath.stat()
    file_modified = datetime.fromtimestamp(file_stat.st_mtime)
    file_size = file_stat.st_size

    # Parse generated timestamp from JSON
    generated_str = data.get('generated', '')
    try:
        generated_date = datetime.fromisoformat(generated_str)
    except:
        generated_date = None

    results = data.get('results', [])
    total_strategies = data.get('total_strategies', 0)
    strategies_passed = data.get('strategies_passed', 0)

    # Analyze each strategy
    strategy_analysis = []
    has_enhanced_mc = False
    has_robustness = False
    has_legacy_mc = False

    for idx, strategy in enumerate(results):
        strategy_fields = set(strategy.keys())

        # Check for enhanced Monte Carlo fields
        enhanced_mc_count = sum(1 for field in ENHANCED_MONTE_CARLO_FIELDS if field in strategy)
        has_enhanced_mc = has_enhanced_mc or enhanced_mc_count > 0

        # Check for robustness score fields
        robustness_count = sum(1 for field in ROBUSTNESS_SCORE_FIELDS if field in strategy)
        has_robustness = has_robustness or robustness_count > 0

        # Check for legacy Monte Carlo fields
        legacy_mc_count = sum(1 for field in LEGACY_MONTE_CARLO_FIELDS if field in strategy)
        has_legacy_mc = has_legacy_mc or legacy_mc_count > 0

        strategy_analysis.append({
            'strategy': f"{strategy.get('symbol', 'Unknown')}_{strategy.get('timeframe', 'Unknown')}",
            'enhanced_mc_fields': enhanced_mc_count,
            'robustness_fields': robustness_count,
            'legacy_mc_fields': legacy_mc_count,
            'total_mc_fields': enhanced_mc_count + robustness_count + legacy_mc_count
        })

    return {
        'file': str(filepath),
        'file_modified': file_modified.isoformat(),
        'file_size': file_size,
        'generated_date': generated_date.isoformat() if generated_date else None,
        'total_strategies': total_strategies,
        'strategies_passed': strategies_passed,
        'has_enhanced_mc': has_enhanced_mc,
        'has_robustness': has_robustness,
        'has_legacy_mc': has_legacy_mc,
        'strategies': strategy_analysis,
        'is_outdated': generated_date and (datetime.now() - generated_date).days > 1
    }


def main():
    """Main verification function."""
    reports_dir = Path('StrategyFactory/reports')

    # Find all backtest result files for all categories and timeframes
    expected_categories = [
        'crypto', 'commodities', 'indices',
        'spot_fx_tier1', 'spot_fx_tier2', 'spot_fx_tier3', 'spot_fx_tier4'
    ]
    expected_timeframes = ['H1', 'H4', 'D1']

    backtest_files = []
    for category in expected_categories:
        for timeframe in expected_timeframes:
            filepath = reports_dir / f'backtest_results_{category}_{timeframe}.json'
            if filepath.exists():
                backtest_files.append(filepath)

    print("=" * 80)
    print("COMPREHENSIVE MONTE CARLO AND ROBUSTNESS SCORE VERIFICATION")
    print("=" * 80)

    all_analyses = []
    for filepath in sorted(backtest_files):
        analysis = analyze_backtest_file(filepath)
        all_analyses.append(analysis)

    # Summary statistics
    total_files = len(all_analyses)
    files_with_enhanced_mc = sum(1 for a in all_analyses if a['has_enhanced_mc'])
    files_with_robustness = sum(1 for a in all_analyses if a['has_robustness'])
    files_with_legacy_mc = sum(1 for a in all_analyses if a['has_legacy_mc'])
    outdated_files = sum(1 for a in all_analyses if a.get('is_outdated', False))

    total_strategies = sum(a['total_strategies'] for a in all_analyses)
    total_passed = sum(a['strategies_passed'] for a in all_analyses)

    print(f"\n📊 OVERALL STATISTICS")
    print(f"   Total backtest files: {total_files}/21")
    print(f"   Total strategies tested: {total_strategies}")
    print(f"   Total strategies passed: {total_passed}")
    print(f"   Overall pass rate: {total_passed/max(total_strategies, 1)*100:.1f}%")

    print(f"\n🔍 MONTE CARLO FIELD ANALYSIS")
    print(f"   Files with enhanced MC fields: {files_with_enhanced_mc}/{total_files}")
    print(f"   Files with robustness scores: {files_with_robustness}/{total_files}")
    print(f"   Files with legacy MC fields: {files_with_legacy_mc}/{total_files}")
    print(f"   Outdated files (generated >1 day ago): {outdated_files}/{total_files}")

    # Per-file breakdown
    print(f"\n📁 PER-FILE BREAKDOWN")
    print("=" * 80)

    categories = defaultdict(dict)
    for analysis in all_analyses:
        filepath = Path(analysis['file'])
        parts = filepath.stem.split('_')
        if len(parts) >= 3:
            category = '_'.join(parts[2:-1])
            timeframe = parts[-1]
            categories[category][timeframe] = analysis

    for category in sorted(categories.keys()):
        print(f"\n{category}:")
        for timeframe in ['H1', 'H4', 'D1']:
            if timeframe in categories[category]:
                analysis = categories[category][timeframe]
                status = []

                if analysis['has_enhanced_mc']:
                    status.append("✅ Enhanced MC")
                elif analysis['has_legacy_mc']:
                    status.append("⚠️  Legacy MC")
                else:
                    status.append("❌ No MC")

                if analysis['has_robustness']:
                    status.append("✅ Robustness")
                else:
                    status.append("❌ No Robustness")

                if analysis.get('is_outdated'):
                    status.append("⚠️  Outdated")

                status_str = " | ".join(status)
                passed = analysis['strategies_passed']
                total = analysis['total_strategies']

                print(f"  {timeframe}: {passed}/{total} passed | {status_str}")

    # Diagnosis
    print(f"\n" + "=" * 80)
    print("DIAGNOSIS")
    print("=" * 80)

    if files_with_robustness == 0:
        print("\n❌ CRITICAL: No backtest results contain robustness scores!")
        print("\nRoot Cause Analysis:")
        print("1. Backtest results were generated with an older version of the code")
        print("2. The enhanced Monte Carlo implementation (AdvancedMonteCarlo) is not being used")
        print("3. Strategies may be failing before reaching the Monte Carlo validation stage")

        if outdated_files > 0:
            print(f"\n⚠️  {outdated_files} files are outdated (generated >1 day ago)")
            print("   These files need to be regenerated with the current codebase")

        if files_with_legacy_mc > 0:
            print(f"\n⚠️  {files_with_legacy_mc} files use legacy Monte Carlo implementation")
            print("   Legacy fields: mc_risk_of_ruin, mc_max_dd_95")
            print("   Missing robustness scores: robustness_score, recommendation, etc.")

    elif files_with_robustness < total_files:
        print(f"\n⚠️  PARTIAL: {total_files - files_with_robustness} files missing robustness scores")
        print("   Some backtests may have failed before Monte Carlo validation stage")

    else:
        print("\n✅ SUCCESS: All backtest results include robustness scores!")

    # Recommendations
    print(f"\n" + "=" * 80)
    print("RECOMMENDATIONS")
    print("=" * 80)

    if files_with_robustness == 0:
        print("\n1. 🔧 RE-RUN ALL BACKTESTS with current codebase:")
        print("   python execution/run_discovery.py --category <CATEGORY> --run-backtest")
        print("\n   Repeat for all 7 categories:")
        print("   - crypto")
        print("   - commodities")
        print("   - indices")
        print("   - spot_fx_tier1")
        print("   - spot_fx_tier2")
        print("   - spot_fx_tier3")
        print("   - spot_fx_tier4")

        print("\n2. 📋 VERIFY RUN_BATCH_BACKTEST.PY IS USING LATEST CODE:")
        print("   - Check that it imports AdvancedMonteCarlo")
        print("   - Verify it calls calculate_robustness_score()")
        print("   - Confirm robustness fields are saved to results")

        print("\n3. 🔍 CHECK BACKTEST LOGS FOR ERRORS:")
        print("   - Look for exceptions during Monte Carlo stage")
        print("   - Verify strategies are passing IS/OS validation")
        print("   - Check if trade counts are sufficient (100+ trades required)")

    print("\n4. 📊 EXPECTED ROBUSTNESS FIELDS:")
    print("   - robustness_score (0-100, higher is better)")
    print("   - robustness_recommendation (excellent/good/fair/poor)")
    print("   - trade_shuffle_score (0-100)")
    print("   - equity_randomization_score (0-100)")
    print("   - parameter_noise_score (0-100)")
    print("   - overall_risk_of_ruin (0-1, lower is better)")
    print("   - worst_max_drawdown (0-1, lower is better)")

    print("\n" + "=" * 80)

    # Exit code based on verification results
    if files_with_robustness == total_files:
        print("✅ VERIFICATION PASSED")
        return 0
    else:
        print("❌ VERIFICATION FAILED - ACTION REQUIRED")
        return 1


if __name__ == '__main__':
    sys.exit(main())
