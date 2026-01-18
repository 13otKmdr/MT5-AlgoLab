#!/usr/bin/env python3
"""
Test Coverage Analysis Script
Analyzes codebase structure and identifies gaps in test coverage
"""

import os
import re
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime

class TestCoverageAnalyzer:
    def __init__(self, root_dir="/home/user/MT5-AlgoLab"):
        self.root = Path(root_dir)
        self.exclude_dirs = {
            'production_builds', '__pycache__', '.git', 'archive',
            '.tmp', 'output', 'reports', '.agent', '.claude', 'skills'
        }
        self.exclude_patterns = {'__init__.py', 'test_*.py', '*_test.py'}

        self.source_files = []
        self.test_files = []
        self.modules = defaultdict(lambda: {'source': [], 'tests': []})

    def is_excluded(self, path):
        """Check if path should be excluded from analysis"""
        parts = path.parts
        return any(excluded in parts for excluded in self.exclude_dirs)

    def is_test_file(self, filename):
        """Check if file is a test file"""
        return filename.startswith('test_') or filename.endswith('_test.py')

    def should_skip_file(self, filename):
        """Check if file should be skipped entirely"""
        return filename == '__init__.py' or filename.startswith('.')

    def scan_codebase(self):
        """Scan entire codebase and categorize files"""
        print("🔍 Scanning codebase...")

        for py_file in self.root.rglob('*.py'):
            if self.is_excluded(py_file):
                continue

            filename = py_file.name
            if self.should_skip_file(filename):
                continue

            # Get module path (relative to root, without filename)
            rel_path = py_file.relative_to(self.root)
            module = rel_path.parent

            if self.is_test_file(filename):
                self.test_files.append(py_file)
                self.modules[str(module)]['tests'].append(py_file)
            else:
                self.source_files.append(py_file)
                self.modules[str(module)]['source'].append(py_file)

        print(f"   Found {len(self.source_files)} source files")
        print(f"   Found {len(self.test_files)} test files")
        print(f"   Across {len(self.modules)} modules\n")

    def analyze_module_coverage(self):
        """Analyze which modules have tests"""
        covered_modules = []
        uncovered_modules = []

        for module_path, files in self.modules.items():
            has_source = len(files['source']) > 0
            has_tests = len(files['tests']) > 0

            if has_source:
                coverage = {
                    'path': module_path,
                    'source_count': len(files['source']),
                    'test_count': len(files['tests']),
                    'has_tests': has_tests,
                    'source_files': [f.name for f in files['source']],
                    'test_files': [f.name for f in files['tests']]
                }

                if has_tests:
                    covered_modules.append(coverage)
                else:
                    uncovered_modules.append(coverage)

        return covered_modules, uncovered_modules

    def analyze_critical_files(self):
        """Identify critical files that should have tests"""
        critical_patterns = {
            'manager': 'Managers coordinate components',
            'controller': 'Controllers orchestrate workflows',
            'validator': 'Validators ensure data integrity',
            'calculator': 'Calculators perform critical math',
            'bridge': 'Bridges connect external systems',
            'executor': 'Executors perform critical actions',
            'compliance': 'Compliance ensures safety rules'
        }

        critical_files = []

        for source_file in self.source_files:
            filename_lower = source_file.name.lower()

            for pattern, reason in critical_patterns.items():
                if pattern in filename_lower:
                    # Check if this file has a corresponding test
                    has_test = self._has_test_file(source_file)

                    critical_files.append({
                        'file': str(source_file.relative_to(self.root)),
                        'pattern': pattern,
                        'reason': reason,
                        'has_test': has_test,
                        'lines': self._count_lines(source_file)
                    })
                    break

        return critical_files

    def _has_test_file(self, source_file):
        """Check if a source file has a corresponding test file"""
        test_name1 = f"test_{source_file.name}"
        test_name2 = source_file.name.replace('.py', '_test.py')

        # Check in same directory
        test_path1 = source_file.parent / test_name1
        test_path2 = source_file.parent / test_name2

        # Check in tests directory
        tests_dir = self.root / 'tests'
        test_path3 = tests_dir / test_name1
        test_path4 = tests_dir / test_name2

        return any([
            test_path1.exists(),
            test_path2.exists(),
            test_path3.exists(),
            test_path4.exists()
        ])

    def _count_lines(self, file_path):
        """Count lines of code (excluding comments and blanks)"""
        try:
            with open(file_path, 'r') as f:
                lines = f.readlines()

            code_lines = 0
            in_multiline_comment = False

            for line in lines:
                stripped = line.strip()

                # Skip blank lines
                if not stripped:
                    continue

                # Handle multiline strings/comments
                if '"""' in stripped or "'''" in stripped:
                    in_multiline_comment = not in_multiline_comment
                    continue

                if in_multiline_comment:
                    continue

                # Skip single-line comments
                if stripped.startswith('#'):
                    continue

                code_lines += 1

            return code_lines
        except Exception as e:
            return 0

    def generate_recommendations(self, uncovered_modules, critical_files):
        """Generate specific testing recommendations"""
        recommendations = []

        # Priority 1: Critical files without tests
        critical_untested = [f for f in critical_files if not f['has_test']]
        if critical_untested:
            recommendations.append({
                'priority': 'HIGH',
                'category': 'Critical Files Without Tests',
                'count': len(critical_untested),
                'items': critical_untested[:5],  # Top 5
                'action': 'Create unit tests for these critical components'
            })

        # Priority 2: Large modules without tests
        large_uncovered = [m for m in uncovered_modules if m['source_count'] >= 3]
        if large_uncovered:
            recommendations.append({
                'priority': 'MEDIUM',
                'category': 'Large Modules Without Tests',
                'count': len(large_uncovered),
                'items': large_uncovered[:5],
                'action': 'Add integration tests for these module groups'
            })

        # Priority 3: Small modules (can be tested quickly)
        small_uncovered = [m for m in uncovered_modules if m['source_count'] < 3]
        if small_uncovered:
            recommendations.append({
                'priority': 'LOW',
                'category': 'Small Files Without Tests',
                'count': len(small_uncovered),
                'items': small_uncovered[:5],
                'action': 'Quick wins - add basic tests for these files'
            })

        return recommendations

    def generate_report(self):
        """Generate comprehensive coverage report"""
        print("📊 GENERATING TEST COVERAGE ANALYSIS REPORT\n")
        print("=" * 70)

        # Scan codebase
        self.scan_codebase()

        # Analyze coverage
        covered, uncovered = self.analyze_module_coverage()
        critical_files = self.analyze_critical_files()

        # Calculate statistics
        total_modules = len(covered) + len(uncovered)
        coverage_pct = (len(covered) / total_modules * 100) if total_modules > 0 else 0

        print(f"\n📈 OVERALL STATISTICS")
        print("-" * 70)
        print(f"Total Source Files:     {len(self.source_files)}")
        print(f"Total Test Files:       {len(self.test_files)}")
        print(f"Modules with Tests:     {len(covered)} / {total_modules} ({coverage_pct:.1f}%)")
        print(f"Critical Files Found:   {len(critical_files)}")
        print(f"Critical Untested:      {sum(1 for f in critical_files if not f['has_test'])}")

        # Covered modules
        print(f"\n✅ MODULES WITH TEST COVERAGE ({len(covered)})")
        print("-" * 70)
        for mod in sorted(covered, key=lambda x: x['path']):
            print(f"   {mod['path']}")
            print(f"      Source: {mod['source_count']} files | Tests: {mod['test_count']} files")

        # Uncovered modules
        print(f"\n❌ MODULES WITHOUT TEST COVERAGE ({len(uncovered)})")
        print("-" * 70)
        for mod in sorted(uncovered, key=lambda x: -x['source_count']):
            print(f"   {mod['path']} ({mod['source_count']} source files)")
            for src in mod['source_files']:
                print(f"      - {src}")

        # Critical files analysis
        print(f"\n🔴 CRITICAL FILES ANALYSIS")
        print("-" * 70)
        for cf in sorted(critical_files, key=lambda x: (not x['has_test'], -x['lines'])):
            status = "✓ TESTED" if cf['has_test'] else "✗ UNTESTED"
            print(f"   [{status}] {cf['file']} ({cf['lines']} LOC)")
            print(f"      Reason: {cf['reason']}")

        # Recommendations
        recommendations = self.generate_recommendations(uncovered, critical_files)

        print(f"\n💡 TESTING RECOMMENDATIONS")
        print("=" * 70)
        for rec in recommendations:
            print(f"\n[{rec['priority']} PRIORITY] {rec['category']}")
            print(f"   Count: {rec['count']}")
            print(f"   Action: {rec['action']}\n")

            for item in rec['items']:
                if 'file' in item:  # Critical file
                    print(f"      • {item['file']} ({item['lines']} LOC)")
                else:  # Module
                    print(f"      • {item['path']} ({item['source_count']} files)")

        # Save JSON report
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'statistics': {
                'total_source_files': len(self.source_files),
                'total_test_files': len(self.test_files),
                'modules_with_tests': len(covered),
                'modules_without_tests': len(uncovered),
                'coverage_percentage': coverage_pct,
                'critical_files_total': len(critical_files),
                'critical_files_untested': sum(1 for f in critical_files if not f['has_test'])
            },
            'covered_modules': covered,
            'uncovered_modules': uncovered,
            'critical_files': critical_files,
            'recommendations': recommendations
        }

        output_file = self.root / 'output' / 'test_coverage_analysis.json'
        output_file.parent.mkdir(exist_ok=True)

        with open(output_file, 'w') as f:
            json.dump(report_data, f, indent=2)

        print(f"\n💾 Full report saved to: {output_file}")
        print("=" * 70)

        return report_data


if __name__ == '__main__':
    analyzer = TestCoverageAnalyzer()
    analyzer.generate_report()
