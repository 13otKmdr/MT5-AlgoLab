#!/usr/bin/env python3
"""Verify transpiler test file structure and imports."""

import sys
import ast
from pathlib import Path

# Add current directory to Python path
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

def verify_test_file():
    """Verify the test file can be parsed and has correct structure."""
    print("Verifying test_transpiler.py...")

    # Parse the test file
    with open('tests/test_transpiler.py', 'r', encoding='utf-8') as f:
        content = f.read()

    try:
        tree = ast.parse(content)
        print("✓ Test file has valid Python syntax")
    except SyntaxError as e:
        print(f"✗ Syntax error: {e}")
        return False

    # Count test functions
    test_functions = [
        node.name for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')
    ]

    print(f"✓ Found {len(test_functions)} test functions")

    # Verify imports
    imports_found = {
        'pytest': False,
        'MQ5Parser': False,
        'generate_indicator_ast': False,
        'transpile_file': False,
    }

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if 'pytest' in alias.name:
                    imports_found['pytest'] = True
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                if 'mq5_parser' in node.module:
                    for alias in node.names:
                        if 'MQ5Parser' in alias.name:
                            imports_found['MQ5Parser'] = True
                elif 'python_ast_generator' in node.module:
                    for alias in node.names:
                        if 'generate_indicator_ast' in alias.name:
                            imports_found['generate_indicator_ast'] = True
                elif 'transpile' in node.module:
                    for alias in node.names:
                        if 'transpile_file' in alias.name:
                            imports_found['transpile_file'] = True

    print("\nImport verification:")
    for name, found in imports_found.items():
        status = "✓" if found else "✗"
        print(f"  {status} {name}")

    all_imports_found = all(imports_found.values())
    if all_imports_found:
        print("\n✓ All required imports present")
    else:
        print("\n✗ Some imports missing")

    return all_imports_found

def verify_transpiler_modules():
    """Verify transpiler modules can be imported."""
    print("\nVerifying transpiler modules...")

    try:
        from tools.transpiler.mq5_parser import MQ5Parser
        print("✓ MQ5Parser imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import MQ5Parser: {e}")
        return False

    try:
        from tools.transpiler.python_ast_generator import generate_indicator_ast
        print("✓ generate_indicator_ast imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import generate_indicator_ast: {e}")
        return False

    try:
        from tools.transpiler.transpile import transpile_file
        print("✓ transpile_file imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import transpile_file: {e}")
        return False

    return True

if __name__ == "__main__":
    success = True

    success &= verify_test_file()
    success &= verify_transpiler_modules()

    if success:
        print("\n" + "=" * 60)
        print("✓ All verifications passed!")
        print("=" * 60)
        sys.exit(0)
    else:
        print("\n" + "=" * 60)
        print("✗ Some verifications failed")
        print("=" * 60)
        sys.exit(1)
