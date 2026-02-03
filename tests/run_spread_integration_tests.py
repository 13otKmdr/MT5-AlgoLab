"""
Custom test runner for spread integration tests (works without pytest)
"""
import sys
import os
import unittest
import site

# Add user site-packages to path for pandas/numpy
if 'user_site' in dir(site):
    user_site = site.getusersitepackages()
    if user_site not in sys.path:
        sys.path.insert(0, user_site)

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the test module
from test_spread_integration import (
    TestSpreadCalculator,
    TestSpreadInPosition,
    TestSpreadInBacktestEngine,
    TestSpreadInMetrics,
    TestSpreadConfigLoader
)

def run_tests():
    """Run all spread integration tests and report results"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestSpreadCalculator))
    suite.addTests(loader.loadTestsFromTestCase(TestSpreadInPosition))
    suite.addTests(loader.loadTestsFromTestCase(TestSpreadInBacktestEngine))
    suite.addTests(loader.loadTestsFromTestCase(TestSpreadInMetrics))
    suite.addTests(loader.loadTestsFromTestCase(TestSpreadConfigLoader))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print("\n" + "="*70)
    print(f"Results: {result.testsRun} tests")
    print(f"  Passed: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  Failed: {len(result.failures)}")
    print(f"  Errors: {len(result.errors)}")
    print("="*70)

    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
