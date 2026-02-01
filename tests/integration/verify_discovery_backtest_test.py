"""
Verification script for test_discovery_to_backtest.py
Checks test file exists and has correct structure
"""
import sys
from pathlib import Path


def verify_test_file():
    """Verify the test file structure and completeness"""
    test_file = Path(__file__).parent / "test_discovery_to_backtest.py"

    print(f"Verifying {test_file.name}...")
    print("=" * 80)

    # Check file exists
    if not test_file.exists():
        print(f"✗ Test file not found: {test_file}")
        return False

    # Read file content
    with open(test_file, 'r') as f:
        content = f.read()

    # Count test classes and methods
    lines = content.split('\n')

    test_classes = []
    current_class = None
    test_count = 0

    for line in lines:
        stripped = line.strip()
        if stripped.startswith('class ') and 'Test' in stripped:
            # Extract class name
            class_name = stripped.split('(')[0].replace('class ', '').strip()
            current_class = class_name
            test_classes.append((class_name, 0))
        elif stripped.startswith('def test_') and current_class:
            test_count += 1
            if test_classes:
                test_classes[-1] = (test_classes[-1][0], test_classes[-1][1] + 1)

    # Report findings
    print(f"\nTest Structure:")
    print(f"  Total test classes: {len(test_classes)}")
    print(f"  Total test methods: {test_count}")
    print()

    print("Test Classes:")
    for class_name, count in test_classes:
        print(f"  - {class_name}: {count} tests")

    # Verify required content
    print("\nRequired Content:")
    checks = [
        ('pytest import', 'import pytest' in content),
        ('numpy import', 'import numpy' in content),
        ('pandas import', 'import pandas' in content),
        ('IndicatorLibrary import', 'IndicatorLibrary' in content),
        ('DynamicNNFXStrategy import', 'DynamicNNFXStrategy' in content),
        ('BacktestEngine import', 'BacktestEngine' in content),
        ('Module docstring', '"""' in content and 'Integration tests' in content),
        ('@pytest.fixture', '@pytest.fixture' in content),
    ]

    for check_name, result in checks:
        print(f"  {'✓' if result else '✗'} {check_name}")

    # Count fixtures
    fixture_count = content.count('@pytest.fixture')
    print(f"\n  Found {fixture_count} fixtures")

    print("\n" + "=" * 80)
    print(f"✓ Test file structure verified")
    print(f"  File: {test_file}")
    print(f"  Size: {len(content)} characters")
    print(f"  Total: {test_count} tests across {len(test_classes)} classes")
    print("\nNote: Requires numpy, pandas to run. Install with:")
    print("  pip install numpy pandas")
    print("\nRun tests with:")
    print("  pytest tests/integration/test_discovery_to_backtest.py -v")
    print("  or")
    print("  python tests/integration/run_discovery_backtest_tests.py")

    return all(result for _, result in checks)


if __name__ == "__main__":
    try:
        success = verify_test_file()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
