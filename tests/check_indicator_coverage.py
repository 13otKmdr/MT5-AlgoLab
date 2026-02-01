"""
Calculate coverage percentage for DiscoveryEngine.indicators module.
"""
import json
import sys
import os

# Add user site-packages to path
import site
sys.path.append(site.USER_SITE)

def calculate_indicator_coverage():
    """Calculate coverage for DiscoveryEngine.indicators from coverage.json."""
    try:
        with open('coverage.json', 'r') as f:
            data = json.load(f)

        files = data.get('files', {})

        # Filter for DiscoveryEngine.indicators files
        indicator_files = {}
        for file_path, file_data in files.items():
            normalized_path = file_path.replace('\\', '/')
            if 'DiscoveryEngine/indicators' in normalized_path:
                # Skip __init__.py files
                if not file_path.endswith('__init__.py'):
                    indicator_files[file_path] = file_data

        if not indicator_files:
            print("ERROR: No indicator files found in coverage report")
            return False

        # Calculate totals
        total_statements = 0
        covered_lines = 0

        print("\n" + "=" * 80)
        print("Coverage Report for DiscoveryEngine.indicators")
        print("=" * 80)
        print(f"\nFound {len(indicator_files)} indicator files\n")

        # Sort by coverage percentage
        file_coverage = []
        for file_path, file_data in indicator_files.items():
            summary = file_data.get('summary', {})
            num_statements = summary.get('num_statements', 0)
            covered = summary.get('covered_lines', 0)
            coverage_pct = summary.get('percent_covered', 0.0)

            total_statements += num_statements
            covered_lines += covered

            file_coverage.append((file_path, num_statements, covered, coverage_pct))

        # Sort by coverage percentage (descending)
        file_coverage.sort(key=lambda x: x[3], reverse=True)

        # Print individual file coverage
        for file_path, num_statements, covered, coverage_pct in file_coverage:
            if num_statements > 0:
                filename = file_path.split('\\')[-1].split('/')[-1]
                print(f"  {filename:40s} {covered:5d}/{num_statements:5d} statements ({coverage_pct:5.1f}%)")

        # Calculate overall coverage
        overall_coverage = (covered_lines / total_statements * 100) if total_statements > 0 else 0

        print("\n" + "=" * 80)
        print(f"TOTAL: {covered_lines}/{total_statements} statements covered ({overall_coverage:.2f}%)")
        print("=" * 80)

        # Check if meets 80% threshold
        if overall_coverage >= 80.0:
            print(f"\n✓ COVERAGE TARGET MET: {overall_coverage:.2f}% >= 80%")
            return True
        else:
            print(f"\n✗ COVERAGE TARGET NOT MET: {overall_coverage:.2f}% < 80%")
            print(f"   Need {total_statements * 0.8 - covered_lines:.0f} more covered lines")
            return False

    except FileNotFoundError:
        print("ERROR: coverage.json not found. Run tests first.")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = calculate_indicator_coverage()
    sys.exit(0 if success else 1)
