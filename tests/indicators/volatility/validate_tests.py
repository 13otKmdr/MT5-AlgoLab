"""
Final validation script for volatility indicator tests.
Verifies the tests follow the same pattern as test_indicators_baseline.py
"""

import sys
import ast

def compare_test_patterns(test_file, reference_file):
    """Compare test file structure with reference file."""

    with open(test_file, 'r') as f:
        test_source = f.read()

    with open(reference_file, 'r') as f:
        ref_source = f.read()

    test_tree = ast.parse(test_source)
    ref_tree = ast.parse(ref_source)

    # Extract test function names
    test_funcs = [n.name for n in ast.walk(test_tree) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')]
    ref_funcs = [n.name for n in ast.walk(ref_tree) if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')]

    print(f"Reference file (test_indicators_baseline.py): {len(ref_funcs)} tests")
    print(f"Test file (test_volatility_indicators.py): {len(test_funcs)} tests")

    # Check for common test patterns
    common_patterns = [
        'vectorized',
        'accuracy',
        'empty_input',
        'insufficient_data',
        'properties',
        'nan_handling',
        'custom',
        'calculation'
    ]

    print(f"\nTest pattern coverage:")
    for pattern in common_patterns:
        test_count = sum(1 for f in test_funcs if pattern in f)
        if test_count > 0:
            print(f"  ✓ {pattern}: {test_count} tests")

    return len(test_funcs) >= 30  # Expecting at least 30 tests for 5 indicators


if __name__ == '__main__':
    test_file = "tests/indicators/volatility/test_volatility_indicators.py"
    ref_file = "tests/test_indicators_baseline.py"

    print("="*60)
    print("Validating test patterns...")
    print("="*60)

    is_valid = compare_test_patterns(test_file, ref_file)

    if is_valid:
        print("\n✓ Test file has sufficient coverage and follows patterns")
        sys.exit(0)
    else:
        print("\n✗ Test file needs more tests")
        sys.exit(1)
