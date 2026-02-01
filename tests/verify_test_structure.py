"""
Verification script for test_walk_forward.py
Validates test structure without requiring pytest
"""
import sys
import ast

def verify_test_file():
    """Verify test_walk_forward.py has proper structure"""
    print("=" * 60)
    print("TEST VERIFICATION: tests/test_walk_forward.py")
    print("=" * 60)

    # Parse the test file
    with open('tests/test_walk_forward.py', 'r') as f:
        source = f.read()

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        print(f"❌ SYNTAX ERROR: {e}")
        return False

    # Extract test functions
    test_functions = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
            # Get docstring
            docstring = ast.get_docstring(node)
            test_functions.append({
                'name': node.name,
                'docstring': docstring,
                'lineno': node.lineno
            })

    print(f"\n✅ Test file is syntactically valid")
    print(f"📊 Found {len(test_functions)} test functions\n")

    # Group by functionality
    categories = {
        'initialization': [],
        'window_generation': [],
        'validation': [],
        'splitting': [],
        'metrics': [],
        'degradation': []
    }

    for test_func in test_functions:
        name = test_func['name']
        if 'initialization' in name:
            categories['initialization'].append(name)
        elif 'generate_windows' in name:
            categories['window_generation'].append(name)
        elif 'validate' in name:
            categories['validation'].append(name)
        elif 'split' in name:
            categories['splitting'].append(name)
        elif 'metrics' in name:
            categories['metrics'].append(name)
        elif 'degradation' in name:
            categories['degradation'].append(name)
        else:
            categories.setdefault('other', []).append(name)

    print("Test Categories:")
    print("-" * 60)
    for category, tests in categories.items():
        if tests:
            print(f"\n{category.upper()} ({len(tests)} tests):")
            for test in tests:
                print(f"  ✓ {test}")

    # Verify WalkForwardAnalyzer can be imported
    print("\n" + "=" * 60)
    print("IMPORT VERIFICATION")
    print("=" * 60)

    try:
        # Check if the file exists
        import os
        if not os.path.exists('StrategyFactory/backtesting/walk_forward.py'):
            print("❌ WalkForwardAnalyzer module file not found")
            return False

        # Try to parse the module
        with open('StrategyFactory/backtesting/walk_forward.py', 'r') as f:
            module_source = f.read()

        module_tree = ast.parse(module_source)

        # Find WalkForwardAnalyzer class
        analyzer_class = None
        for node in ast.walk(module_tree):
            if isinstance(node, ast.ClassDef) and node.name == 'WalkForwardAnalyzer':
                analyzer_class = node
                break

        if not analyzer_class:
            print("❌ WalkForwardAnalyzer class not found")
            return False

        # Extract methods
        methods = []
        for node in analyzer_class.body:
            if isinstance(node, ast.FunctionDef):
                methods.append(node.name)

        print(f"\n✅ WalkForwardAnalyzer class found")
        print(f"📊 Found {len(methods)} methods\n")

        # Verify key methods exist
        key_methods = [
            '__init__',
            'generate_windows',
            'validate_data_sufficiency',
            'split_data',
            'calculate_aggregate_metrics',
            'detect_degradation',
            'run'
        ]

        print("Key Methods:")
        print("-" * 60)
        for method in key_methods:
            if method in methods:
                print(f"  ✓ {method}")
            else:
                print(f"  ❌ {method} MISSING")
                return False

        print("\n" + "=" * 60)
        print("✅ ALL VERIFICATIONS PASSED")
        print("=" * 60)
        print(f"\n📈 Test Coverage:")
        print(f"  - Total test functions: {len(test_functions)}")
        print(f"  - Total class methods: {len(methods)}")
        print(f"  - Coverage estimate: {len(test_functions) / len(methods) * 100:.1f}%")
        print(f"\n⚠️  Note: To actually run tests, install requirements:")
        print(f"     pip install -r requirements.txt")
        print(f"     pytest tests/test_walk_forward.py -v")

        return True

    except Exception as e:
        print(f"❌ Error during verification: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = verify_test_file()
    sys.exit(0 if success else 1)
