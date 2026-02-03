"""
Simple structure verification for indicator test fixtures
Verifies files exist and have valid Python syntax
"""
import ast
import os
import sys


def verify_file_syntax(filepath):
    """Verify Python file has valid syntax"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        return True, "Syntax OK"
    except SyntaxError as e:
        return False, f"Syntax Error: {e}"
    except Exception as e:
        return False, f"Error: {e}"


def verify_fixture_functions(filepath, required_functions):
    """Verify required fixture functions are defined"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()

        tree = ast.parse(code)
        defined_functions = [node.name for node in ast.walk(tree)
                            if isinstance(node, ast.FunctionDef)]

        missing = [f for f in required_functions if f not in defined_functions]
        if missing:
            return False, f"Missing fixtures: {', '.join(missing)}"

        return True, f"All {len(required_functions)} fixtures present"
    except Exception as e:
        return False, f"Error: {e}"


def main():
    """Run verification"""
    print("=" * 70)
    print("Indicator Test Infrastructure - Structure Verification")
    print("=" * 70)

    base_dir = os.path.dirname(__file__)

    # Verify indicator_data.py
    print("\n1. Verifying tests/fixtures/indicator_data.py")
    indicator_data_path = os.path.join(base_dir, 'indicator_data.py')
    exists = os.path.exists(indicator_data_path)

    if not exists:
        print(f"   ✗ File does not exist: {indicator_data_path}")
        return 1
    else:
        print(f"   ✓ File exists")

    # Check syntax
    syntax_ok, syntax_msg = verify_file_syntax(indicator_data_path)
    if syntax_ok:
        print(f"   ✓ {syntax_msg}")
    else:
        print(f"   ✗ {syntax_msg}")
        return 1

    # Check required fixtures
    required_fixtures = [
        'sample_ohlcv_data',
        'sample_ohlcv_data_20',
        'sample_ohlcv_data_50',
        'sample_ohlcv_trending_up',
        'sample_ohlcv_trending_down',
        'sample_ohlcv_sideways',
        'sample_ohlcv_volatile',
        'sample_ohlcv_with_nan',
        'sample_ohlcv_empty',
        'sample_ohlcv_single_value',
        'sample_close_prices',
        'sample_close_prices_20',
        'sample_close_prices_trending',
        'sample_close_prices_volatile',
    ]

    fixtures_ok, fixtures_msg = verify_fixture_functions(indicator_data_path, required_fixtures)
    if fixtures_ok:
        print(f"   ✓ {fixtures_msg}")
    else:
        print(f"   ✗ {fixtures_msg}")
        return 1

    # Verify indicator_test_helpers.py
    print("\n2. Verifying tests/helpers/indicator_test_helpers.py")
    helpers_path = os.path.join(base_dir, '..', 'helpers', 'indicator_test_helpers.py')
    exists = os.path.exists(helpers_path)

    if not exists:
        print(f"   ✗ File does not exist: {helpers_path}")
        return 1
    else:
        print(f"   ✓ File exists")

    # Check syntax
    syntax_ok, syntax_msg = verify_file_syntax(helpers_path)
    if syntax_ok:
        print(f"   ✓ {syntax_msg}")
    else:
        print(f"   ✗ {syntax_msg}")
        return 1

    # Check required helpers
    required_helpers = [
        'assert_shape_match',
        'assert_warmup_period',
        'assert_valid_values',
        'assert_value_range',
        'assert_no_nan_propagation',
        'assert_recurrence_relation',
        'assert_indicator_output',
        'verify_indicator_output',
    ]

    helpers_ok, helpers_msg = verify_fixture_functions(helpers_path, required_helpers)
    if helpers_ok:
        print(f"   ✓ {helpers_msg}")
    else:
        print(f"   ✗ {helpers_msg}")
        return 1

    # Summary
    print("\n" + "=" * 70)
    print("✓ ALL VERIFICATION CHECKS PASSED")
    print("=" * 70)
    print("\nFiles created/verified:")
    print(f"  - tests/fixtures/indicator_data.py ({len(required_fixtures)} fixtures)")
    print(f"  - tests/helpers/indicator_test_helpers.py ({len(required_helpers)} helpers)")
    print("\nNote: Runtime verification requires numpy to be installed.")
    print("      File structure and syntax are valid.")
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
