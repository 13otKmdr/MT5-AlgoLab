#!/usr/bin/env python
"""
Comprehensive test suite runner with coverage enforcement.
Runs all tests and verifies ≥70% coverage for DiscoveryEngine.
"""
import sys
import os
import subprocess
import json
import site

# Add user site-packages to path for --user installed packages
sys.path.append(site.USER_SITE)
# Add project root to path
sys.path.insert(0, '.')

def run_pytest_with_coverage():
    """Run pytest with coverage enforcement."""
    print("=" * 80)
    print("Running Comprehensive Test Suite with Coverage Enforcement")
    print("=" * 80)
    print()

    # Build pytest command
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "--cov=DiscoveryEngine",
        "--cov-fail-under=70",
        "--cov-report=term-missing",
        "--cov-report=html",
        "--cov-report=json:coverage_report.json",
        "-v",
        "tests/"
    ]

    print(f"Command: {' '.join(cmd)}")
    print()

    # Add user site-packages to PYTHONPATH for subprocess
    env = os.environ.copy()
    pythonpath = env.get('PYTHONPATH', '')
    user_site = site.USER_SITE
    if pythonpath:
        env['PYTHONPATH'] = f"{user_site}{os.pathsep}{pythonpath}"
    else:
        env['PYTHONPATH'] = user_site

    # Run pytest
    try:
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes timeout
        )

        # Print output
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr, file=sys.stderr)

        print()
        print("=" * 80)
        print("Test Summary")
        print("=" * 80)

        # Parse coverage from JSON if available
        try:
            with open('coverage_report.json', 'r') as f:
                coverage_data = json.load(f)

            totals = coverage_data.get('totals', {})
            coverage_pct = totals.get('percent_covered', 0.0)

            print(f"Overall Coverage: {coverage_pct:.1f}%")

            # Check if coverage meets threshold
            if coverage_pct >= 70.0:
                print(f"✓ Coverage meets 70% threshold")
            else:
                print(f"✗ Coverage below 70% threshold (needs {70.0 - coverage_pct:.1f}% more)")

            # Show per-module coverage
            print()
            print("Per-Module Coverage:")
            files = coverage_data.get('files', {})
            for filepath, file_data in files.items():
                if 'DiscoveryEngine' in filepath:
                    summary = file_data.get('summary', {})
                    pct = summary.get('percent_covered', 0.0)
                    num_statements = summary.get('num_statements', 0)
                    missing = summary.get('missing_lines', 0)
                    print(f"  {filepath}: {pct:.1f}% ({num_statements} statements, {missing} missing)")

        except Exception as e:
            print(f"Could not parse coverage report: {e}")

        print()
        print(f"Exit Code: {result.returncode}")

        if result.returncode == 0:
            print("✓ All tests passed and coverage threshold met!")
            print("=" * 80)
            return True
        else:
            print("✗ Tests failed or coverage threshold not met")
            print("=" * 80)
            return False

    except subprocess.TimeoutExpired:
        print("✗ Tests timed out after 5 minutes")
        return False
    except Exception as e:
        print(f"✗ Error running tests: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main entry point."""
    success = run_pytest_with_coverage()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
