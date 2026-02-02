#!/usr/bin/env python
"""
Syntax check for pilot indicators
Verifies all indicator files are syntactically correct
"""
import ast
import sys

def check_syntax(filepath):
    """Check if a Python file has valid syntax"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        return True, None
    except SyntaxError as e:
        return False, str(e)

def main():
    print("=" * 60)
    print("PILOT INDICATOR SYNTAX VERIFICATION")
    print("=" * 60)

    indicators = [
        'DiscoveryEngine/indicators/pilot/momentum.py',
        'DiscoveryEngine/indicators/pilot/roc.py',
        'DiscoveryEngine/indicators/pilot/dema.py',
        'DiscoveryEngine/indicators/pilot/rsi.py',
        'DiscoveryEngine/indicators/pilot/atr.py',
        'DiscoveryEngine/indicators/pilot/macd.py',
        'DiscoveryEngine/indicators/pilot/cci.py',
        'DiscoveryEngine/indicators/pilot/alma.py',
        'DiscoveryEngine/indicators/pilot/keltner_channel.py',
        'DiscoveryEngine/indicators/pilot/ichimoku.py',
        'DiscoveryEngine/indicators/pilot/__init__.py',
    ]

    all_valid = True
    for filepath in indicators:
        valid, error = check_syntax(filepath)
        if valid:
            print(f"✓ {filepath.split('/')[-1]}: Valid syntax")
        else:
            print(f"✗ {filepath.split('/')[-1]}: Syntax error")
            print(f"  {error}")
            all_valid = False

    # Check test file
    test_file = 'tests/indicators/pilot/test_pilot_indicators.py'
    valid, error = check_syntax(test_file)
    if valid:
        print(f"✓ test_pilot_indicators.py: Valid syntax")
    else:
        print(f"✗ test_pilot_indicators.py: Syntax error")
        print(f"  {error}")
        all_valid = False

    print("\n" + "=" * 60)
    if all_valid:
        print("✓ ALL SYNTAX CHECKS PASSED")
        print("=" * 60)
        return 0
    else:
        print("✗ SOME SYNTAX CHECKS FAILED")
        print("=" * 60)
        return 1

if __name__ == '__main__':
    sys.exit(main())
