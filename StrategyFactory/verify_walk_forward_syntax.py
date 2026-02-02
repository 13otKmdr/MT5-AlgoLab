"""
Simple syntax and structure verification for walk-forward slippage integration
Checks code without importing heavy dependencies
"""
import sys
import ast
import json
from pathlib import Path


def check_file_syntax(filepath):
    """Check that a Python file has valid syntax"""
    print(f"  Checking syntax of {filepath}...")
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code)
        print(f"  ✓ Syntax valid")
        return True
    except SyntaxError as e:
        print(f"  ✗ Syntax error: {e}")
        return False


def check_imports(filepath, required_imports):
    """Check that required imports exist in file"""
    print(f"  Checking imports in {filepath}...")
    with open(filepath, 'r', encoding='utf-8') as f:
        code = f.read()

    tree = ast.parse(code)
    imports = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split('.')[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module)

    missing = []
    for req_import in required_imports:
        if req_import not in imports:
            missing.append(req_import)

    if missing:
        print(f"  ✗ Missing imports: {missing}")
        return False
    else:
        print(f"  ✓ All required imports present: {required_imports}")
        return True


def check_function_exists(filepath, function_name):
    """Check that a function exists in the file"""
    print(f"  Checking for function '{function_name}'...")
    with open(filepath, 'r', encoding='utf-8') as f:
        code = f.read()

    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            print(f"  ✓ Function '{function_name}' found")
            return True

    print(f"  ✗ Function '{function_name}' not found")
    return False


def check_method_signature(filepath, class_name, method_name, param_name):
    """Check that a method has a specific parameter"""
    print(f"  Checking {class_name}.{method_name}() for parameter '{param_name}'...")
    with open(filepath, 'r', encoding='utf-8') as f:
        code = f.read()

    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == method_name:
                    params = [arg.arg for arg in item.args.args]
                    if param_name in params:
                        print(f"  ✓ Parameter '{param_name}' found in {class_name}.{method_name}()")
                        return True
                    else:
                        print(f"  ✗ Parameter '{param_name}' not found in {class_name}.{method_name}()")
                        print(f"    Available parameters: {params}")
                        return False

    print(f"  ✗ Method {class_name}.{method_name}() not found")
    return False


def check_code_pattern(filepath, pattern):
    """Check that a code pattern exists in the file"""
    print(f"  Checking for pattern: '{pattern[:50]}...'...")
    with open(filepath, 'r', encoding='utf-8') as f:
        code = f.read()

    if pattern in code:
        print(f"  ✓ Pattern found")
        return True
    else:
        print(f"  ✗ Pattern not found")
        return False


def main():
    print("="*80)
    print("WALK-FORWARD SLIPPAGE INTEGRATION - STRUCTURE VERIFICATION")
    print("="*80)

    results = []

    # Test 1: Check run_walk_forward.py syntax
    print("\nTest 1: run_walk_forward.py syntax")
    filepath = Path("StrategyFactory/run_walk_forward.py")
    if filepath.exists():
        result = check_file_syntax(filepath)
        results.append(result)
    else:
        print(f"  ✗ File not found: {filepath}")
        results.append(False)

    # Test 2: Check required imports in run_walk_forward.py
    print("\nTest 2: run_walk_forward.py imports")
    if filepath.exists():
        # Check for the actual import statement
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        has_import = 'from backtesting.slippage_models import create_slippage_model' in code
        if has_import:
            print("  ✓ Correct import statement found")
            results.append(True)
        else:
            print("  ✗ Import statement not found")
            results.append(False)
    else:
        results.append(False)

    # Test 3: Check create_slippage_model_from_config function exists
    print("\nTest 3: create_slippage_model_from_config function")
    if filepath.exists():
        result = check_function_exists(filepath, 'create_slippage_model_from_config')
        results.append(result)
    else:
        results.append(False)

    # Test 4: Check walk_forward.py syntax
    print("\nTest 4: walk_forward.py syntax")
    filepath2 = Path("StrategyFactory/backtesting/walk_forward.py")
    if filepath2.exists():
        result = check_file_syntax(filepath2)
        results.append(result)
    else:
        print(f"  ✗ File not found: {filepath2}")
        results.append(False)

    # Test 5: Check WalkForwardAnalyzer.run() has slippage_model parameter
    print("\nTest 5: WalkForwardAnalyzer.run() signature")
    if filepath2.exists():
        result = check_method_signature(filepath2, 'WalkForwardAnalyzer', 'run', 'slippage_model')
        results.append(result)
    else:
        results.append(False)

    # Test 6: Check that BacktestEngine is called with slippage_model
    print("\nTest 6: BacktestEngine initialization with slippage_model")
    if filepath2.exists():
        pattern = "BacktestEngine(strategy, initial_balance=initial_balance, slippage_model=slippage_model)"
        result = check_code_pattern(filepath2, pattern)
        results.append(result)
    else:
        results.append(False)

    # Test 7: Check walk_forward.json has slippage_pips field
    print("\nTest 7: walk_forward.json config structure")
    config_path = Path("StrategyFactory/config/walk_forward.json")
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = json.load(f)
        if 'backtest' in config and 'slippage_pips' in config['backtest']:
            print(f"  ✓ walk_forward.json has backtest.slippage_pips = {config['backtest']['slippage_pips']}")
            results.append(True)
        else:
            print(f"  ✗ walk_forward.json missing backtest.slippage_pips")
            results.append(False)
    else:
        print(f"  ✗ Config file not found: {config_path}")
        results.append(False)

    # Summary
    print("\n" + "="*80)
    print(f"VERIFICATION RESULTS: {sum(results)}/{len(results)} tests passed")
    print("="*80)

    if all(results):
        print("✓ All structure checks passed!")
        print("\nChanges implemented:")
        print("  1. run_walk_forward.py imports create_slippage_model")
        print("  2. create_slippage_model_from_config() helper function added")
        print("  3. Slippage model loaded from config and passed to analyzer")
        print("  4. WalkForwardAnalyzer.run() accepts slippage_model parameter")
        print("  5. BacktestEngine initialized with slippage_model")
        return 0
    else:
        print("✗ Some checks failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
