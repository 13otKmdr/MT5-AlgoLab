"""
Test runner script for indicator tests with coverage report.
Runs all indicator tests and generates code coverage report.
"""
import sys
import site
import os
import glob

# Add user site-packages to path for --user installed packages
sys.path.append(site.USER_SITE)

# Add project root to path
sys.path.insert(0, '.')

def run_tests_with_coverage():
    """Run indicator tests with coverage."""
    print("=" * 70)
    print("Running Indicator Tests with Coverage")
    print("=" * 70)

    # Import pytest directly (it's in user site-packages)
    try:
        import pytest
        print(f"\nUsing pytest version: {pytest.__version__}\n")

        # Get current directory (should be tests/)
        current_dir = os.path.dirname(os.path.abspath(__file__))

        # Find all indicator test files
        test_pattern = os.path.join(current_dir, 'test_indicators*.py')
        test_files = glob.glob(test_pattern)

        if not test_files:
            print(f"ERROR: No test files found matching pattern: {test_pattern}")
            return False

        print(f"Found {len(test_files)} test files:")
        for test_file in test_files:
            print(f"  - {os.path.basename(test_file)}")
        print()

        # Run pytest with coverage
        args = [
            *test_files,
            '--cov=DiscoveryEngine.indicators',
            '--cov-report=term-missing',
            '--cov-report=html',
            '-v'
        ]

        print(f"Running pytest with {len(test_files)} test files...\n")

        result = pytest.main(args)

        # Print summary
        print("\n" + "=" * 70)
        if result == 0:
            print("✓ All tests PASSED")
        else:
            print("✗ Some tests FAILED")
        print("=" * 70)

        return result == 0

    except ImportError as e:
        print(f"\nERROR: Could not import pytest: {e}")
        print("Please ensure pytest is installed: pip install pytest pytest-cov --user")
        return False

if __name__ == '__main__':
    success = run_tests_with_coverage()
    sys.exit(0 if success else 1)
