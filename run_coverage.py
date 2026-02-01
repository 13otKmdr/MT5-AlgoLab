#!/usr/bin/env python
"""Run coverage report and verify 70%+ target achieved."""

import sys
import subprocess

def main():
    # Run pytest with coverage
    cmd = [
        sys.executable,
        "-m", "pytest",
        "--cov=DiscoveryEngine",
        "--cov=StrategyFactory",
        "--cov=execution",
        "--cov-report=term-missing",
        "--cov-report=html:coverage_html",
        "--cov-report=json:coverage.json",
        "-v"
    ]

    print("Running coverage analysis...")
    print(f"Command: {' '.join(cmd)}")
    print()

    result = subprocess.run(cmd, capture_output=True, text=True)

    # Print output
    print(result.stdout)
    if result.stderr:
        print("STDERR:", result.stderr, file=sys.stderr)

    # Extract coverage percentage
    for line in result.stdout.split('\n'):
        if 'TOTAL' in line and '%' in line:
            parts = line.split()
            # Find the percentage column (usually last column with %)
            for i, part in enumerate(reversed(parts)):
                if '%' in part:
                    try:
                        coverage_pct = float(part.replace('%', ''))
                        print(f"\n{'='*60}")
                        print(f"TOTAL COVERAGE: {coverage_pct}%")
                        print(f"{'='*60}")

                        if coverage_pct >= 70:
                            print("✓ PASS: Coverage meets 70%+ target")
                            return 0
                        else:
                            print(f"✗ FAIL: Coverage below 70% (need {70 - coverage_pct:.1f}% more)")
                            return 1
                    except (ValueError, IndexError) as e:
                        print(f"Error parsing coverage: {e}")
                        continue

    print("\nCould not find TOTAL coverage line in output")
    return 2

if __name__ == "__main__":
    sys.exit(main())
