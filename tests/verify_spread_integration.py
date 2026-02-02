"""
Verification script for spread integration tests
Checks that test file syntax is valid and structure is correct
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def verify_test_structure():
    """Verify test file structure without running tests"""
    print("Verifying spread integration tests...")

    # Check test file exists
    test_file = os.path.join(os.path.dirname(__file__), 'test_spread_integration.py')
    if not os.path.exists(test_file):
        print("❌ Test file not found")
        return False

    # Check test file is readable
    try:
        with open(test_file, 'r') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ Cannot read test file: {e}")
        return False

    # Check for required test classes
    required_classes = [
        'TestSpreadCalculator',
        'TestSpreadInPosition',
        'TestSpreadInBacktestEngine',
        'TestSpreadInMetrics',
        'TestSpreadConfigLoader'
    ]

    missing_classes = []
    for cls in required_classes:
        if f'class {cls}' not in content:
            missing_classes.append(cls)

    if missing_classes:
        print(f"❌ Missing test classes: {', '.join(missing_classes)}")
        return False

    # Check for key test methods
    required_tests = [
        'test_calculator_initialization',
        'test_adjust_entry_price_long',
        'test_adjust_exit_price_long',
        'test_position_entry_spread',
        'test_partial_close_with_spread',
        'test_engine_with_spread_config',
        'test_entry_with_spread_adjustment',
        'test_total_spread_cost_tracked'
    ]

    missing_tests = []
    for test in required_tests:
        if f'def {test}' not in content:
            missing_tests.append(test)

    if missing_tests:
        print(f"❌ Missing test methods: {', '.join(missing_tests)}")
        return False

    # Verify syntax by compiling
    try:
        compile(content, test_file, 'exec')
        print("✓ Test file syntax is valid")
    except SyntaxError as e:
        print(f"❌ Syntax error in test file: {e}")
        return False

    # Count test methods
    test_count = content.count('def test_')
    print(f"✓ Found {test_count} test methods")

    # Verify imports
    required_imports = [
        'unittest',
        'SpreadCalculator',
        'SpreadConfigLoader',
        'Position',
        'PerformanceMetrics',
        'BacktestEngine'
    ]

    missing_imports = []
    for imp in required_imports:
        if imp not in content:
            missing_imports.append(imp)

    if missing_imports:
        print(f"❌ Missing imports: {', '.join(missing_imports)}")
        return False

    print("✓ All required imports present")
    print("✓ Test structure verified successfully")
    print("\nTest classes found:")
    for cls in required_classes:
        print(f"  - {cls}")

    return True


if __name__ == "__main__":
    success = verify_test_structure()
    sys.exit(0 if success else 1)
