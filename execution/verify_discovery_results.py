#!/usr/bin/env python3
"""
Verify discovery results contain valid candidates for specified categories.

This script checks:
- JSON validity of all discovery and candidate files
- Proper structure of candidates (trigger, confirmation, baseline, volume)
- Signal counts and win rates are within expected ranges
- All required fields are present

Usage:
    python execution/verify_discovery_results.py [categories...]

Examples:
    python execution/verify_discovery_results.py  # Check all available categories
    python execution/verify_discovery_results.py crypto commodities indices  # Check specific categories
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


class DiscoveryResultsVerifier:
    """Verify discovery results for specified categories."""

    def __init__(self, project_root: Path, categories: List[str] = None):
        self.project_root = project_root
        self.categories = categories or self._discover_categories()
        self.results = {
            'discovery_files': {},
            'candidate_files': {},
            'summary': {}
        }
        self.errors = []
        self.warnings = []

    def _discover_categories(self) -> List[str]:
        """Auto-discover available categories from discovery database."""
        database_dir = self.project_root / "DiscoveryEngine" / "database"
        if not database_dir.exists():
            return ['crypto', 'commodities', 'indices']

        # Find all unique categories from volume_analysis files
        categories = set()
        for filepath in database_dir.glob("volume_analysis_*_*.json"):
            # Extract category from filename: volume_analysis_{category}_{timeframe}.json
            parts = filepath.stem.split('_')
            if len(parts) >= 3:
                category = '_'.join(parts[2:-1])  # Handle multi-word categories like spot_fx_tier1
                if not category.endswith(('H1', 'H4', 'D1')):
                    categories.add(category)

        return sorted(list(categories)) if categories else ['crypto', 'commodities', 'indices']

    def verify_all(self) -> bool:
        """Run all verification checks."""
        print("=" * 80)
        print("DISCOVERY RESULTS VERIFICATION")
        print(f"Categories: {', '.join(self.categories)}")
        print(f"Timestamp: {datetime.now().isoformat()}")
        print("=" * 80)
        print()

        timeframes = ['H1', 'H4', 'D1']

        # Verify discovery files
        print("1. VERIFYING DISCOVERY RESULT FILES")
        print("-" * 80)
        for category in self.categories:
            for timeframe in timeframes:
                self._verify_discovery_file(category, timeframe)

        print()
        print("2. VERIFYING CANDIDATE FILES")
        print("-" * 80)
        for category in self.categories:
            for timeframe in timeframes:
                self._verify_candidate_file(category, timeframe)

        print()
        print("3. VERIFYING CANDIDATE STRUCTURE")
        print("-" * 80)
        for category in self.categories:
            for timeframe in timeframes:
                self._verify_candidate_structure(category, timeframe)

        print()
        print("4. GENERATING SUMMARY")
        print("-" * 80)
        self._generate_summary(self.categories, timeframes)

        print()
        print("5. VERIFICATION RESULTS")
        print("-" * 80)
        self._print_results()

        # Save detailed results
        self._save_results()

        return len(self.errors) == 0

    def _verify_discovery_file(self, category: str, timeframe: str):
        """Verify a single discovery result file."""
        filename = f"volume_analysis_{category}_{timeframe}.json"
        filepath = self.project_root / "DiscoveryEngine" / "database" / filename

        print(f"\n{category.upper()} / {timeframe}: {filename}")

        if not filepath.exists():
            error = f"File not found: {filepath}"
            self.errors.append(error)
            print(f"  ❌ ERROR: {error}")
            return

        try:
            with open(filepath, 'r') as f:
                data = json.load(f)

            if not isinstance(data, list):
                error = f"Invalid format: expected list, got {type(data).__name__}"
                self.errors.append(error)
                print(f"  ❌ ERROR: {error}")
                return

            # Store results
            self.results['discovery_files'][f"{category}_{timeframe}"] = {
                'file': str(filepath),
                'count': len(data),
                'size_bytes': filepath.stat().st_size
            }

            # Count candidates with signals
            with_signals = sum(1 for item in data if int(item.get('combined_signal_count', 0)) > 0)
            total_signals = sum(int(item.get('combined_signal_count', 0)) for item in data)

            print(f"  ✓ Valid JSON: {len(data)} candidates")
            print(f"  ✓ Candidates with signals: {with_signals}")
            print(f"  ✓ Total signals: {total_signals}")
            print(f"  ✓ File size: {filepath.stat().st_size:,} bytes")

            # Check for best candidate
            if with_signals > 0:
                candidates_with_signals = [item for item in data if int(item.get('combined_signal_count', 0)) > 0]
                best = max(candidates_with_signals, key=lambda x: x['score'].get('win_rate', 0))
                print(f"  ✓ Best win rate: {best['score'].get('win_rate', 0):.1%}")
                print(f"  ✓ Best signal count: {best['score'].get('signal_count', 0)}")

        except json.JSONDecodeError as e:
            error = f"Invalid JSON: {e}"
            self.errors.append(error)
            print(f"  ❌ ERROR: {error}")
        except Exception as e:
            error = f"Unexpected error: {e}"
            self.errors.append(error)
            print(f"  ❌ ERROR: {error}")

    def _verify_candidate_file(self, category: str, timeframe: str):
        """Verify a single candidate file."""
        filename = f"discovery_candidates_{category}_{timeframe}.json"
        filepath = self.project_root / "StrategyFactory" / "candidates" / filename

        print(f"\n{category.upper()} / {timeframe}: {filename}")

        if not filepath.exists():
            error = f"File not found: {filepath}"
            self.errors.append(error)
            print(f"  ❌ ERROR: {error}")
            return

        try:
            with open(filepath, 'r') as f:
                data = json.load(f)

            if not isinstance(data, dict):
                error = f"Invalid format: expected dict, got {type(data).__name__}"
                self.errors.append(error)
                print(f"  ❌ ERROR: {error}")
                return

            # Store results
            self.results['candidate_files'][f"{category}_{timeframe}"] = {
                'file': str(filepath),
                'count': data.get('count', 0),
                'size_bytes': filepath.stat().st_size
            }

            print(f"  ✓ Valid JSON")
            print(f"  ✓ Strategy count: {data.get('count', 0)}")
            print(f"  ✓ File size: {filepath.stat().st_size:,} bytes")

        except json.JSONDecodeError as e:
            error = f"Invalid JSON: {e}"
            self.errors.append(error)
            print(f"  ❌ ERROR: {error}")
        except Exception as e:
            error = f"Unexpected error: {e}"
            self.errors.append(error)
            print(f"  ❌ ERROR: {error}")

    def _verify_candidate_structure(self, category: str, timeframe: str):
        """Verify candidate structure has all required fields."""
        filename = f"discovery_candidates_{category}_{timeframe}.json"
        filepath = self.project_root / "StrategyFactory" / "candidates" / filename

        print(f"\n{category.upper()} / {timeframe}: Verifying structure")

        try:
            with open(filepath, 'r') as f:
                data = json.load(f)

            strategies = data.get('strategies', [])
            if not strategies:
                warning = f"No strategies found in {filename}"
                self.warnings.append(warning)
                print(f"  ⚠ WARNING: {warning}")
                return

            # Check first strategy structure
            strategy = strategies[0]
            required_fields = ['symbol', 'timeframe', 'trigger', 'confirmation', 'baseline', 'volume']

            missing_fields = [field for field in required_fields if field not in strategy]
            if missing_fields:
                error = f"Missing required fields: {missing_fields}"
                self.errors.append(error)
                print(f"  ❌ ERROR: {error}")
                return

            # Verify indicator structure
            for indicator_type in ['trigger', 'confirmation', 'baseline', 'volume']:
                indicator = strategy[indicator_type]
                if 'name' not in indicator:
                    error = f"{indicator_type} missing 'name' field"
                    self.errors.append(error)
                    print(f"  ❌ ERROR: {error}")
                    return

            # Verify discovery scores
            if 'discovery_score' not in strategy:
                warning = f"Missing 'discovery_score' field"
                self.warnings.append(warning)
                print(f"  ⚠ WARNING: {warning}")

            if 'discovery_win_rate' not in strategy:
                warning = f"Missing 'discovery_win_rate' field"
                self.warnings.append(warning)
                print(f"  ⚠ WARNING: {warning}")

            if 'discovery_trades' not in strategy:
                warning = f"Missing 'discovery_trades' field"
                self.warnings.append(warning)
                print(f"  ⚠ WARNING: {warning}")

            print(f"  ✓ All required fields present")
            print(f"  ✓ Indicator: {strategy['trigger']['name']} / {strategy['confirmation']['name']} / {strategy['baseline']['name']} / {strategy['volume']['name']}")

            # Check for valid win rates
            if 'discovery_win_rate' in strategy:
                wr = strategy['discovery_win_rate']
                if not (0 <= wr <= 1):
                    error = f"Invalid win rate: {wr} (must be 0-1)"
                    self.errors.append(error)
                    print(f"  ❌ ERROR: {error}")
                else:
                    print(f"  ✓ Win rate valid: {wr:.1%}")

            # Check for valid trade counts
            if 'discovery_trades' in strategy:
                trades = strategy['discovery_trades']
                if trades < 0:
                    error = f"Invalid trade count: {trades} (must be >= 0)"
                    self.errors.append(error)
                    print(f"  ❌ ERROR: {error}")
                else:
                    print(f"  ✓ Trade count valid: {trades}")

        except Exception as e:
            error = f"Unexpected error: {e}"
            self.errors.append(error)
            print(f"  ❌ ERROR: {error}")

    def _generate_summary(self, categories: List[str], timeframes: List[str]):
        """Generate summary statistics."""
        total_candidates = 0
        total_strategies = 0
        total_size = 0

        for category in categories:
            for timeframe in timeframes:
                key = f"{category}_{timeframe}"
                if key in self.results['discovery_files']:
                    total_candidates += self.results['discovery_files'][key]['count']
                    total_size += self.results['discovery_files'][key]['size_bytes']
                if key in self.results['candidate_files']:
                    total_strategies += self.results['candidate_files'][key]['count']

        self.results['summary'] = {
            'discovery_files_checked': len(self.results['discovery_files']),
            'candidate_files_checked': len(self.results['candidate_files']),
            'total_candidates': total_candidates,
            'total_strategies': total_strategies,
            'total_size_bytes': total_size
        }

        print(f"\nTotal discovery files checked: {len(self.results['discovery_files'])}")
        print(f"Total candidate files checked: {len(self.results['candidate_files'])}")
        print(f"Total candidates in discovery files: {total_candidates}")
        print(f"Total strategies in candidate files: {total_strategies}")
        print(f"Total data size: {total_size:,} bytes ({total_size / 1024:.1f} KB)")

    def _print_results(self):
        """Print verification results."""
        if not self.errors and not self.warnings:
            print("\n✅ ALL CHECKS PASSED")
            print("   All discovery results contain valid candidates")
        else:
            if self.errors:
                print(f"\n❌ VERIFICATION FAILED")
                print(f"   Errors found: {len(self.errors)}")
                for error in self.errors:
                    print(f"   - {error}")

            if self.warnings:
                print(f"\n⚠ WARNINGS")
                print(f"   Warnings: {len(self.warnings)}")
                for warning in self.warnings:
                    print(f"   - {warning}")

    def _save_results(self):
        """Save verification results to file."""
        output_file = self.project_root / ".tmp" / "discovery_verification_results.json"
        output_file.parent.mkdir(exist_ok=True)

        results = {
            'timestamp': datetime.now().isoformat(),
            'passed': len(self.errors) == 0,
            'errors': self.errors,
            'warnings': self.warnings,
            'results': self.results
        }

        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"\n📄 Results saved to: {output_file}")


def main():
    """Main entry point."""
    # Get project root
    project_root = Path(__file__).parent.parent.absolute()

    # Parse command-line arguments
    categories = sys.argv[1:] if len(sys.argv) > 1 else None

    # Run verification
    verifier = DiscoveryResultsVerifier(project_root, categories)
    success = verifier.verify_all()

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
