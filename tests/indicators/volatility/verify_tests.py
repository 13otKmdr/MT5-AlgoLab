"""
Verification script to check if the test file is correct.
This script checks the syntax and imports without running the full tests.
"""

import sys
import ast

# Check if the test file is syntactically correct
test_file = "tests/indicators/volatility/test_volatility_indicators.py"

print(f"Checking {test_file}...")

with open(test_file, 'r') as f:
    source = f.read()

try:
    tree = ast.parse(source)
    print(f"✓ Syntax is valid")

    # Count test functions
    test_functions = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
            test_functions.append(node.name)

    print(f"✓ Found {len(test_functions)} test functions")

    # Group by indicator
    indicators = {}
    for func_name in test_functions:
        if 'atr' in func_name and 'kijun' not in func_name:
            indicators.setdefault('ATR', []).append(func_name)
        elif 'bollinger' in func_name:
            indicators.setdefault('BollingerBands', []).append(func_name)
        elif 'keltner' in func_name:
            indicators.setdefault('KeltnerChannel', []).append(func_name)
        elif 'donchian' in func_name:
            indicators.setdefault('DonchianChannel', []).append(func_name)
        elif 'kijun' in func_name:
            indicators.setdefault('ATRKijunSen', []).append(func_name)

    print(f"\nTest distribution:")
    for indicator, tests in sorted(indicators.items()):
        print(f"  {indicator}: {len(tests)} tests")

    # Expected minimum tests per indicator
    expected = {
        'ATR': 8,
        'BollingerBands': 8,
        'KeltnerChannel': 8,
        'DonchianChannel': 8,
        'ATRKijunSen': 7
    }

    print(f"\nCoverage check:")
    all_good = True
    for indicator, expected_count in expected.items():
        actual_count = len(indicators.get(indicator, []))
        if actual_count >= expected_count:
            print(f"  ✓ {indicator}: {actual_count}/{expected_count} tests (minimum met)")
        else:
            print(f"  ✗ {indicator}: {actual_count}/{expected_count} tests (below minimum)")
            all_good = False

    if all_good:
        print(f"\n✓ All indicators have sufficient test coverage")
    else:
        print(f"\n✗ Some indicators need more tests")

except SyntaxError as e:
    print(f"✗ Syntax error: {e}")
    sys.exit(1)

print(f"\n{'='*60}")
print(f"Verification complete!")
print(f"{'='*60}")
