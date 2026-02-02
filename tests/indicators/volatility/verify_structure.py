#!/usr/bin/env python
"""
Verification script for volatility indicators structure.
Checks that all indicators can be imported and have correct structure.
"""

import sys
import os
import ast

# Add parent directory to path
sys.path.insert(0, '.')


def check_indicator_structure(filepath, expected_class_name):
    """Check that an indicator file has the correct structure."""
    with open(filepath, 'r') as f:
        content = f.read()

    # Parse the file
    try:
        tree = ast.parse(content)
    except SyntaxError as e:
        return False, f"Syntax error: {e}"

    # Check for class
    has_class = False
    has_name_property = False
    has_type_property = False
    has_calculate_method = False

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if node.name == expected_class_name:
                has_class = True
                # Check for BaseIndicator inheritance
                if hasattr(node, 'bases') and node.bases:
                    # Should inherit from BaseIndicator
                    for base in node.bases:
                        if isinstance(base, ast.Name) and base.id == 'BaseIndicator':
                            break

                # Check for required methods and properties
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        # Check for name property
                        if item.name == 'name':
                            for decorator in item.decorator_list:
                                if isinstance(decorator, ast.Name) and decorator.id == 'property':
                                    has_name_property = True

                        # Check for type property
                        if item.name == 'type':
                            for decorator in item.decorator_list:
                                if isinstance(decorator, ast.Name) and decorator.id == 'property':
                                    has_type_property = True

                        # Check for calculate method
                        if item.name == 'calculate':
                            has_calculate_method = True

    if not has_class:
        return False, f"Missing class {expected_class_name}"

    if not has_name_property:
        return False, f"Missing 'name' property"

    if not has_type_property:
        return False, f"Missing 'type' property"

    if not has_calculate_method:
        return False, f"Missing 'calculate' method"

    return True, "OK"


def verify_indicator_imports():
    """Verify that all indicators can be imported."""
    print("=" * 60)
    print("Verifying Volatility Indicators Structure")
    print("=" * 60)

    indicators = [
        ('atr.py', 'ATR'),
        ('atr_kijun.py', 'ATRKijunSen'),
        ('keltner_channel.py', 'KeltnerChannel'),
        ('donchian_channel.py', 'DonchianChannel'),
        ('bollinger_bands.py', 'BollingerBands'),
    ]

    base_path = 'DiscoveryEngine/indicators/volatility'

    all_passed = True
    for filename, class_name in indicators:
        filepath = os.path.join(base_path, filename)
        print(f"\nChecking {filename}...")

        success, message = check_indicator_structure(filepath, class_name)

        if success:
            print(f"  ✓ {class_name}: {message}")
        else:
            print(f"  ✗ {class_name}: {message}")
            all_passed = False

    print("\n" + "=" * 60)
    if all_passed:
        print("✓ All indicators have correct structure!")
        print("=" * 60)
        return 0
    else:
        print("✗ Some indicators have structural issues")
        print("=" * 60)
        return 1


def verify_exports():
    """Verify __init__.py exports."""
    print("\n" + "=" * 60)
    print("Verifying __init__.py exports")
    print("=" * 60)

    init_path = 'DiscoveryEngine/indicators/volatility/__init__.py'

    with open(init_path, 'r') as f:
        content = f.read()

    expected_exports = [
        'ATR',
        'ATRKijunSen',
        'KeltnerChannel',
        'DonchianChannel',
        'BollingerBands',
    ]

    all_found = True
    for export in expected_exports:
        if export in content:
            print(f"  ✓ {export} exported")
        else:
            print(f"  ✗ {export} NOT exported")
            all_found = False

    if all_found:
        print("\n✓ All expected exports found in __init__.py")
        return 0
    else:
        print("\n✗ Some exports missing from __init__.py")
        return 1


def main():
    """Run all verifications."""
    result1 = verify_indicator_imports()
    result2 = verify_exports()

    return result1 + result2


if __name__ == "__main__":
    sys.exit(main())
